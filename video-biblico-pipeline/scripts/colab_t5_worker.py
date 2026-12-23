"""Isolated T5 worker for experimental LTX execution."""

import argparse
import json
from pathlib import Path

from vbp.colab_bridge import validate_request


def encode(request_path, output_path, model_root):
    request = validate_request(
        json.loads(
            Path(request_path).read_text(encoding="utf-8")
        )
    )

    output_path = Path(output_path)
    model_root = Path(model_root)

    if output_path.exists():
        raise FileExistsError(output_path)

    import torch
    import sentencepiece as spm

    from transformers import T5EncoderModel
    from safetensors.torch import save_file

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")

    free_gib = torch.cuda.mem_get_info()[0] / 1024**3

    if free_gib < 12:
        raise RuntimeError("Insufficient GPU memory")

    tokenizer = spm.SentencePieceProcessor(
        model_file=str(
            model_root / "t5/tokenizer/spiece.model"
        )
    )

    if tokenizer.pad_id() != 0 or tokenizer.eos_id() != 1:
        raise ValueError("Unexpected tokenizer configuration")

    encoder = T5EncoderModel.from_pretrained(
        str(model_root / "t5/text_encoder"),
        torch_dtype=torch.float16,
        low_cpu_mem_usage=True,
        device_map={"": "cuda:0"},
        local_files_only=True,
    ).eval()

    ids = tokenizer.encode(
        request["prompt"],
        out_type=int,
    )[:127] + [tokenizer.eos_id()]

    mask = [1] * len(ids)
    padding = 128 - len(ids)

    ids += [tokenizer.pad_id()] * padding
    mask += [0] * padding

    input_ids = torch.tensor(
        [ids], dtype=torch.long, device="cuda"
    )

    attention_mask = torch.tensor(
        [mask], dtype=torch.long, device="cuda"
    )

    with torch.inference_mode():
        embeddings = encoder(
            input_ids=input_ids,
            attention_mask=attention_mask,
        ).last_hidden_state.detach().cpu()

    if tuple(embeddings.shape) != (1, 128, 4096):
        raise ValueError("Invalid embedding shape")

    if not torch.isfinite(embeddings).all().item():
        raise ValueError("Non-finite embeddings")

    save_file(
        {
            "prompt_embeds": embeddings.contiguous(),
            "prompt_attention_mask": (
                attention_mask.cpu().contiguous()
            ),
        },
        str(output_path),
        metadata={
            "request_sha256": request["request_sha256"]
        },
    )

    print("BIBLR_T5_WORKER_PASS", flush=True)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("request", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("model_root", type=Path)

    args = parser.parse_args()

    encode(
        args.request,
        args.output,
        args.model_root,
    )


if __name__ == "__main__":
    main()
