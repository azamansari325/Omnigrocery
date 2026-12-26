import re
import torch
from PIL import Image
from transformers import DonutProcessor, VisionEncoderDecoderModel
import os

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

MODEL_NAME = "naver-clova-ix/donut-base-finetuned-cord-v2"

_processor = None
_model = None
_device = "cuda" if torch.cuda.is_available() else "cpu"


def _load_model():
    global _processor, _model
    if _processor is None or _model is None:
        print(f"Loading Donut model ({MODEL_NAME}) on {_device}... this may take a while on first run.")
        _processor = DonutProcessor.from_pretrained(MODEL_NAME, local_files_only=True)
        _model = VisionEncoderDecoderModel.from_pretrained(MODEL_NAME, local_files_only=True)
        _model.to(_device)
        _model.eval()
        print("Donut model loaded.")
    return _processor, _model


def parse_receipt_image(image: Image.Image) -> dict:
    """
    Runs a receipt image through Donut and returns a structured dict,
    e.g. {"menu": [{"nm": "Milk", "price": "3,500", "cnt": "1"}, ...], "total": {...}}
    """
    processor, model = _load_model()

    pixel_values = processor(image, return_tensors="pt").pixel_values.to(_device)

    task_prompt = "<s_cord-v2>"
    decoder_input_ids = processor.tokenizer(
        task_prompt, add_special_tokens=False, return_tensors="pt"
    ).input_ids.to(_device)

    with torch.no_grad():
        outputs = model.generate(
            pixel_values,
            decoder_input_ids=decoder_input_ids,
            max_length=model.decoder.config.max_position_embeddings,
            pad_token_id=processor.tokenizer.pad_token_id,
            eos_token_id=processor.tokenizer.eos_token_id,
            use_cache=True,
            bad_words_ids=[[processor.tokenizer.unk_token_id]],
            return_dict_in_generate=True,
        )

    sequence = processor.batch_decode(outputs.sequences)[0]
    sequence = sequence.replace(processor.tokenizer.eos_token, "")
    sequence = sequence.replace(processor.tokenizer.pad_token, "")
    sequence = re.sub(r"<.*?>", "", sequence, count=1).strip()  # strip the leading task token

    return processor.token2json(sequence)