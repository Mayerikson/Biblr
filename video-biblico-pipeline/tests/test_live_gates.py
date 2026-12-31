"""LIVE publication needs a recorded license per file and a clean report of the same video."""
import csv
import json

import pytest

from vbp import episode_report, ficha, publish
from vbp.asset_registry import add_asset
from vbp.assets import Manifest, check_licenses
from vbp.obs import StageResult
from vbp.state import sha256_file


def generated(ep, name="imagens/cena_001.png", data=b"pixels", **sidecar):
    path = ep / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    Manifest(path.parent).record(path.stem, path, "entrada", generated=True)
    if sidecar:
        key = "audio_sha256" if name.startswith("audio") else "image_sha256"
        path.with_name(path.name + ".json").write_text(
            json.dumps({key: sha256_file(path), **sidecar}), encoding="utf-8")
    return path


def package(ep, **values):
    (ep / "pacote.json").write_text(json.dumps({"schema": publish.PACOTE, "video_sha256": sha256_file(ep / "video.mp4"),
                                                "infantil": True, "aviso_ia": True, **values}), encoding="utf-8")


def ready(ep, cfg, **report):
    """An episode that passes both gates, so each test breaks exactly one thing."""
    (ep / "roteiro.json").write_text(json.dumps({"titulo": "T", "descricao_youtube": "D"}), encoding="utf-8")
    (ep / "video.mp4").write_bytes(b"video")
    generated(ep, license="Apache-2.0")
    generated(ep, "audio/cena_001.wav", b"som", license="Apache-2.0 (hexgrad/Kokoro-82M)")
    (ep / "relatorio.json").write_text(json.dumps({
        "schema": episode_report.SCHEMA, "status": "READY_FOR_HUMAN_REVIEW", "falhas_criticas": [],
        "video_sha256": sha256_file(ep / "video.mp4"), **report}), encoding="utf-8")
    record = {k: "x" for k in ficha.ENTREGA + ficha.PUBLICACAO}
    ficha.salvar(ep / ficha.NOME, {**record, "schema": ficha.SCHEMA, "nota_do_founder": 4, "video_sha256": sha256_file(ep / "video.mp4"),
                                   "resultados": dict.fromkeys(ficha.LEITURAS)})
    package(ep)
    cfg["publicacao"]["client_secret"] = str(ep / "nao-existe.json")
    cfg["publicacao"]["token_path"] = str(ep / "sem-token.json")


def live_reason(ep, cfg):
    with pytest.raises(StageResult) as stopped:
        publish.publish(ep, cfg, live=True)
    assert stopped.value.status == "BLOCKED"
    return str(stopped.value)


def test_clean_episode_passes_both_gates(tmp_path, cfg):
    ready(tmp_path, cfg)
    plan = publish.publish(tmp_path, cfg, live=False)
    assert plan["pendencias_licenca"] == plan["pendencias_qualidade"] == plan["pendencias_ficha"] == []
    # The next stop is the missing Google client, after both gates; nothing is sent.
    assert "requirements-optional" in (why := live_reason(tmp_path, cfg)) or "client_secret" in why


@pytest.mark.parametrize("kids", [True, False])
@pytest.mark.parametrize("ai", [True, False])
def test_audience_and_ai_come_from_the_package(tmp_path, cfg, kids, ai):
    ready(tmp_path, cfg)
    package(tmp_path, infantil=kids, aviso_ia=ai)
    plan = publish.publish(tmp_path, cfg, live=False)
    status = plan["metadata"]["status"]
    assert status["selfDeclaredMadeForKids"] is kids and status["containsSyntheticMedia"] is ai and plan["pendencias_publico"] == []


@pytest.mark.parametrize("values", [{"infantil": None}, {"infantil": "sim"}, {"infantil": 1}, {"video_sha256": "0" * 64}, {"schema": "outro"}, None])
def test_undecided_audience_blocks_live(tmp_path, cfg, values):
    ready(tmp_path, cfg)
    if values is None:
        (tmp_path / "pacote.json").unlink()
    else:
        package(tmp_path, **values)
    assert "público" in live_reason(tmp_path, cfg)
    status = publish.publish(tmp_path, cfg, live=False)["metadata"]["status"]
    assert status["selfDeclaredMadeForKids"] is None and status["containsSyntheticMedia"] is True


@pytest.mark.parametrize("sidecar", [{}, {"license": ""}, {"license": "NAO_REGISTRADA"}, {"provider": "cloudflare_workers_ai"}])
def test_generated_file_without_license_blocks_live(tmp_path, cfg, sidecar):
    ready(tmp_path, cfg)
    (tmp_path / "imagens" / "cena_001.png.json").unlink()
    generated(tmp_path, **sidecar)
    assert "cena_001.png: arquivo gerado sem licença" in live_reason(tmp_path, cfg)
    assert publish.publish(tmp_path, cfg, live=False)["video_id"] is None  # DRY_RUN stays available


def test_generated_audio_is_checked_too(tmp_path, cfg):
    ready(tmp_path, cfg)
    generated(tmp_path, "audio/cena_002.wav", b"outro som")
    assert "audio/cena_002.wav" in live_reason(tmp_path, cfg)


@pytest.mark.parametrize("license_name", ["FLUX Non-Commercial License", "CC BY-NC 4.0", "uso não comercial"])
def test_non_commercial_model_blocks_live(tmp_path, cfg, license_name):
    ready(tmp_path, cfg)
    generated(tmp_path, license=license_name)
    assert "proíbe uso comercial" in live_reason(tmp_path, cfg)


def test_permissive_record_does_not_hide_a_forbidden_one(tmp_path):
    generated(tmp_path, license="FLUX Non-Commercial License")
    (tmp_path / "licencas.csv").write_text(
        "arquivo,autor,licenca,origem\nimagens/cena_001.png,Alguém,Apache-2.0,\n", encoding="utf-8")
    assert "proíbe uso comercial" in check_licenses(tmp_path)[0][0]


def test_license_record_belongs_to_the_exact_bytes(tmp_path):
    path = generated(tmp_path, license="Apache-2.0")
    assert check_licenses(tmp_path)[0] == []
    path.write_bytes(b"trocado")
    assert "alterado" in check_licenses(tmp_path)[0][0]
    Manifest(path.parent).record(path.stem, path, "entrada", generated=True)
    assert "sem licença" in check_licenses(tmp_path)[0][0]  # the old sidecar no longer matches


def test_person_can_register_the_license_but_not_by_wildcard(tmp_path):
    generated(tmp_path)

    def rows(name):
        with (tmp_path / "licencas.csv").open("w", encoding="utf-8", newline="") as fh:
            csv.writer(fh).writerows([["arquivo", "autor", "licenca", "origem"], [name, "Modelo X", "Apache-2.0", ""]])

    rows("imagens/*")
    assert check_licenses(tmp_path)[0]
    rows("imagens/cena_001.png")
    assert check_licenses(tmp_path) == ([], [])


@pytest.mark.parametrize("status,ok", [("GENERATED", True), ("NOT_CONFIRMED", False)])
def test_asset_registry_counts_only_with_confirmed_rights(tmp_path, status, ok):
    generated(tmp_path)
    add_asset(tmp_path, file="imagens/cena_001.png", kind="image", license_name="Apache-2.0", evidence="cartão do modelo",
              rights_status=status, generated_by="teste", model="modelo")
    assert (check_licenses(tmp_path)[0] == []) is ok


def test_failed_report_blocks_live(tmp_path, cfg):
    ready(tmp_path, cfg, status="FAIL", falhas_criticas=["narracao_real"])
    assert "narracao_real" in live_reason(tmp_path, cfg)


@pytest.mark.parametrize("broken", [{"schema": "outro"}, {"video_sha256": "0" * 64}, {"status": "PASS"}, {"falhas_criticas": None}])
def test_unusable_report_blocks_live(tmp_path, cfg, broken):
    ready(tmp_path, cfg, **broken)
    assert "relatório" in live_reason(tmp_path, cfg)


def test_missing_or_stale_report_blocks_live(tmp_path, cfg):
    ready(tmp_path, cfg)
    (tmp_path / "video.mp4").write_bytes(b"nova montagem")
    assert "outro vídeo" in live_reason(tmp_path, cfg)
    (tmp_path / "relatorio.json").unlink()
    assert "ausente" in live_reason(tmp_path, cfg)


def test_real_synthetic_episode_is_refused(cfg, make_pipeline, episode):
    """End to end: placeholder pictures and silent voice render, but can never go LIVE."""
    from vbp import approval
    p = make_pipeline()
    p.state.add_episode(*episode)
    p.run("EP001")
    approval.approve(p.state, "EP001", p.ep_dir("EP001"), "Revisor")
    summary = p.run("EP001")
    assert summary["stages"][-1]["stage"] == "PUBLICACAO"
    assert "--live será bloqueado" in summary["stages"][-1]["reason"]
    plan = json.loads((p.ep_dir("EP001") / "publish_plan.json").read_text(encoding="utf-8"))
    assert plan["pendencias_licenca"] and "narracao_real" in plan["pendencias_qualidade"]
