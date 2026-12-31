"""Regressões do laboratório e dos novos acervos. Sem rede, vídeo ou segredo real."""
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from scripts import folha_filmagens as folha, fontes_radar as fontes


def page(n, licence="CC BY 3.0", wide=1920, tall=1080, files=(480, 1080)):
    return {"title": f"File:Owl {n}.webm", "videoinfo": [{
        "width": wide, "height": tall, "duration": 20, "url": f"https://x/{n}.webm", "sha1": f"s{n}",
        "descriptionurl": f"https://c/{n}", "extmetadata": {
            "LicenseShortName": {"value": licence}, "Artist": {"value": "Teste"}},
        "derivatives": [{"height": h, "src": f"https://x/{n}-{h}.webm", "type": "video/webm"} for h in files]}]}


def hit(n):
    return {"id": n, "user": "Autor", "type": "film", "tags": "owl", "duration": 15,
            "videos": {"tiny": {"width": 480, "height": 270, "url": "https://cdn.pixabay.com/preview"},
                       "medium": {"width": 1280, "height": 720, "url": "https://cdn.pixabay.com/hd"}}}


class Folha(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_original_720_e_limites(self):
        row, _ = folha.ficha(page(1, wide=1280, tall=720, files=(240, 480)))
        self.assertTrue(row["so_original"])
        self.assertEqual(row["arquivo"], "https://x/1.webm")
        for p in (page(1, "CC BY-SA 4.0"), page(2, tall=719), page(3, wide=1279),
                  page(4, wide=1280, tall=1280), page(5, tall=2560), {}):
            self.assertIsNone(folha.ficha(p)[0])

    def test_commons_paginacao_parcial_e_duplicata(self):
        answers = iter([{"warnings": {"search": {"*": "partial results"}}},
                        {"query": {"pages": {"1": page(1)}}, "continue": {"gsroffset": 25}},
                        {"query": {"pages": {"2": page(1), "3": page(2)}}},
                        {"error": {"code": "busy"}}, {"error": {"code": "busy"}}])
        rows, status = folha.coletar("Wikimedia", lambda g: folha.commons(
            ["owl", "coruja"], g, lambda _: next(answers), lambda _: None))
        self.assertEqual(len(rows), 2)
        self.assertEqual(status["estado"], "parcial")

    def test_falha_nao_e_zero(self):
        for obj in ({}, {"error": "negado"}, {"total": 4, "hits": []}):
            _, s = folha.coletar("Pixabay", lambda g: fontes.pixabay(
                "owl", "en", "chave-teste", self.folder, get=lambda *_: obj))
            self.assertIsNone(s["achadas"])
        self.assertFalse(list(self.folder.iterdir()))
        _, s = folha.coletar("Pixabay", lambda g: fontes.pixabay(
            "owl", "en", "chave-teste", self.folder, get=lambda *_: {"total": 0, "hits": []}))
        self.assertEqual(s["achadas"], 0)

    def test_cache_24h_sem_chave_e_uma_consulta(self):
        calls = []
        key = "somente-no-pedido"
        def get(url, headers):
            self.assertIn("lang=pt", url)
            self.assertIn("safesearch=true", url)
            calls.append(1)
            return {"total": 3, "hits": [hit(1), hit(2) | {"type": "animation"}, hit(3) | {"is_ai_generated": True}]}

        def read():
            return list(fontes.pixabay("coruja", "pt", key, self.folder, get=get))
        one, = read()
        self.assertTrue(one["leve"].endswith("preview"))
        self.assertEqual(one["tamanho"], "1280x720")
        file, = self.folder.iterdir()
        self.assertNotIn(key, file.name + file.read_text())
        with patch.object(fontes.time, "time", return_value=file.stat().st_mtime + 86399):
            read()
        self.assertEqual(len(calls), 1)
        with patch.object(fontes.time, "time", return_value=file.stat().st_mtime + 86400):
            read()
        self.assertEqual(len(calls), 2)

    def test_erro_http_e_eco_nao_vazam(self):
        key = "apenas-no-pedido"
        def error(url, headers):
            raise urllib.error.HTTPError(url, 429, key, {}, None)
        for get in (error, lambda *_: {"hits": [], "total": 0, "eco": key}):
            rows, state = folha.coletar("Pixabay", lambda g: fontes.pixabay("owl", "en", key, self.folder, get=get))
            self.assertIsNone(state["achadas"])
            self.assertNotIn(key, str([rows, state]))
            self.assertFalse(list(self.folder.iterdir()))

    def test_archive_confere_cada_item_e_identidade(self):
        requests = []
        def get(url):
            requests.append(url)
            if "advancedsearch" in url:
                self.assertIn("identifier%3AFlickr-", url)
                docs = [{"identifier": u} for u in ["Flickr-1", "Flickr-2", "Flickr-3", "Flickr-4", "outra"]]
                return {"response": {"numFound": len(docs), "docs": docs}}
            uid = url.rsplit("/", 1)[1]
            meta = {"identifier": uid, "mediatype": "movies", "creator": "Autor", "title": "Owl"}
            if uid != "Flickr-3":
                license = "by-nc" if uid == "Flickr-2" else "by"
                meta["licenseurl"] = f"https://creativecommons.org/licenses/{license}/4.0/"
            if uid == "Flickr-4":
                meta["identifier"] = "outra"
            return {"metadata": meta, "files": [{"source": "original", "name": "owl.mp4"}]}
        row, = fontes.archive(["owl"], [], get)
        self.assertEqual(row["id"], "archive:Flickr-1")
        self.assertEqual(len(requests), 5)

    def test_outras_fontes_continuam_e_coverr_desligado(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(folha, "commons", side_effect=OSError), \
                patch.object(fontes, "archive", return_value=[]), patch.object(fontes, "coverr") as coverr, \
                patch.object(fontes, "nasa", return_value=[folha.ficha(page(1))[0]]):
            rows, status = folha.juntar(["owl"], "en", self.folder)
            coverr.assert_not_called()
        self.assertEqual(len(rows), 1)
        self.assertIsNone(status["Wikimedia"]["achadas"])
        self.assertIsNone(status["Pixabay"]["achadas"])
        self.assertEqual(status["Internet Archive"]["achadas"], 0)

    def test_coverr_so_gratis_sem_ia(self):
        def get(url, headers):
            self.assertIn("is_premium%3Afalse", url)
            item = {"id": "x", "title": "owl", "max_width": 1280, "max_height": 720,
                    "duration": 4, "is_ai_generated": False, "is_premium": False,
                    "urls": {"mp4_download": "https://storage.coverr.co/example?token=teste"}}
            return {"total": 3, "hits": [item, item | {"is_premium": True}, item | {"is_ai_generated": True}]}
        row, = fontes.coverr("owl", "chave-teste", get=get)
        self.assertIn("Videos by Coverr", row["licenca"])

    def test_amostra_e_saida_sem_url_de_midia(self):
        rows = [folha.ficha(page(n))[0] | {"fonte": "Pixabay", "arquivo": "oculto"} for n in range(20)]
        self.assertEqual(len(folha.amostra(rows, ["owl"], 33)), 10)
        status = {"Pixabay": {"estado": "ok", "achadas": 20}}
        with patch.object(folha, "juntar", return_value=(rows, status)), patch.object(folha, "olhar", return_value="HTTP 403"):
            result = folha.montar(["owl"], self.folder, "en", self.folder / "cache", 1, False)
        self.assertNotIn("oculto", json.dumps(result))
        self.assertEqual(status["Pixabay"]["falhas_de_leitura"], [1])
        self.assertFalse((self.folder / "trabalho").exists())

    def test_folha_confere_rotacao_do_arquivo(self):
        fake = {"format": {"duration": "4.5"}, "streams": [
            {"width": 1920, "height": 1080, "side_data_list": [{"rotation": -90}]}]}
        with patch.object(folha.subprocess, "run") as run:
            run.return_value.stdout = json.dumps(fake)
            self.assertEqual(folha.medir(self.folder / "x"), (1080, 1920, 4.5))

    def test_tema_livre_e_ordem_de_amostra(self):
        a = folha.ficha(page(1))[0] | {"fonte": "Wikimedia"}
        rows = [a, a | {"titulo": "arco-íris"}, a | {"fonte": "NASA", "titulo": "Rainbow"}]
        selected = folha.amostra(rows, ["arco-íris", "rainbow"], 2)
        self.assertEqual([x["titulo"] for x in selected], ["arco-íris", "Rainbow"])

    def test_nasa_falha_parcial(self):
        with patch.object(folha.cenas, "nasa", side_effect=[[folha.ficha(page(1))[0]], OSError]):
            rows, status = folha.coletar("NASA", lambda g: fontes.nasa(["owl", "coruja"], g))
        self.assertEqual(len(rows), 1)
        self.assertEqual(status["estado"], "parcial")

    def test_pagina_ausente_no_archive_nao_e_zero(self):
        def get(url):
            if "advancedsearch" in url:
                return {"response": {"numFound": 1, "docs": [{"identifier": "Flickr-1"}]}}
            raise TimeoutError
        _, status = folha.coletar("Internet Archive", lambda g: fontes.archive(["owl"], g, get))
        self.assertIsNone(status["achadas"])
        self.assertIn("TimeoutError", status["avisos"][0])

    def test_cache_invalido_nao_vira_zero(self):
        get = lambda *_: {"total": 1, "hits": [hit(1)]}
        list(fontes.pixabay("owl", "en", "chave-teste", self.folder, get=get))
        file, = self.folder.iterdir()
        file.write_text('{"error":"sem acesso","hits":[],"total":0}')
        _, status = folha.coletar("Pixabay", lambda _: fontes.pixabay(
            "owl", "en", "chave-teste", self.folder, get=get))
        self.assertEqual(status["estado"], "falhou")
        self.assertIsNone(status["achadas"])

    def test_todas_indisponiveis_deixa_relatorio_e_falha(self):
        states = {"Wikimedia": {"estado": "falhou", "achadas": None},
                  "Pixabay": {"estado": "sem chave", "achadas": None}}
        with patch.object(folha, "juntar", return_value=([], states)):
            code = folha.main(["--saida", str(self.folder / "saida"), "--buscas", "coruja;owl",
                               "--idioma", "pt", "--confirm-network"])
        self.assertEqual(code, 1)
        page = (self.folder / "saida/folha.md").read_text(encoding="utf-8")
        self.assertIn("Wikimedia — falhou", page)
        self.assertIn("Pixabay — sem chave", page)
        self.assertNotIn("0 candidatas", page)

    def test_complementar_uma_fonte_sem_consultar_outras(self):
        key = "valor-falso-de-teste"
        with patch.dict(os.environ, {"PIXABAY_API_KEY": key}, clear=True), \
                patch.object(folha, "commons") as commons, patch.object(fontes, "nasa") as nasa, \
                patch.object(fontes, "archive") as archive, patch.object(fontes, "pixabay", return_value=[]) as pix:
            rows, status = folha.juntar(["coruja", "owl"], "pt", self.folder, somente="Pixabay")
            pix.assert_called_once_with("coruja", "pt", key, self.folder)
            for other in [commons, nasa, archive]:
                other.assert_not_called()
            self.assertNotIn("PIXABAY_API_KEY", os.environ)
        self.assertEqual(list(status), ["Pixabay"])
        self.assertEqual(rows, [])

    def test_coverr_sempre_exige_opcao_e_chave(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(fontes, "coverr") as search:
            _, status = folha.juntar(["owl"], "en", self.folder, coverr=True, somente="Coverr")
            self.assertEqual(status["Coverr"]["estado"], "sem chave")
            search.assert_not_called()
