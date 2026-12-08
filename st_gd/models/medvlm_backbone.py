"""
Frozen MedVLM language backbone + LoRA on attention projections.
"""
import torch
import torch.nn as nn
from peft import LoraConfig, get_peft_model


class MedVLMLanguageBackbone(nn.Module):
    """
    Wraps a MedVLM (or generic HF causal LM) text encoder.

    - Base weights FROZEN.
    - LoRA adapters added on q_proj / v_proj / k_proj / o_proj.
    """

    def __init__(
        self,
        medvlm_path: str,
        lora_r: int = 8,
        lora_alpha: int = 16,
        lora_dropout: float = 0.05,
    ):
        super().__init__()

        from transformers import AutoModel, AutoTokenizer

        self.tokenizer = AutoTokenizer.from_pretrained(medvlm_path)
        base_lm = AutoModel.from_pretrained(medvlm_path, trust_remote_code=True)

        # --- add LoRA ---
        lora_cfg = LoraConfig(
            r=lora_r,
            lora_alpha=lora_alpha,
            lora_dropout=lora_dropout,
            bias="none",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        )
        self.lm = get_peft_model(base_lm, lora_cfg)

        # LoRA params trainable, base frozen (PEFT handles this internally,
        # but we make it explicit)
        for name, p in self.lm.named_parameters():
            if "lora_" not in name:
                p.requires_grad = False

    def forward(self, text_queries, max_length: int = 64):
        """
        Args:
            text_queries: list[str]
        Returns:
            text_features: (B, L, C)
            attention_mask: (B, L)
        """
        enc = self.tokenizer(
            text_queries,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt",
        ).to(next(self.parameters()).device)

        out = self.lm(
            input_ids=enc["input_ids"],
            attention_mask=enc["attention_mask"],
            output_hidden_states=True,
        )
        # last hidden state
        text_features = out.last_hidden_state
        return text_features, enc["attention_mask"]