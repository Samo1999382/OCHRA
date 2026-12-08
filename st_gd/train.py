"""
Simple training loop for ST-GD.
"""
import yaml
import torch
from torch.utils.data import DataLoader

from st_gd.interface import STGDInterface
from st_gd.data.dataset import STVGDataset, collate_fn
from st_gd.utils.losses import stgd_loss


def main(config_path: str = "configs/default.yaml"):
    with open(config_path) as f:
        cfg = yaml.safe_load(f)

    dataset = STVGDataset(
        root=cfg["data"]["hcstvg_v1_root"],
        split="train",
        max_frames=cfg["data"]["max_frames"],
        image_size=cfg["data"]["image_size"],
    )
    loader = DataLoader(
        dataset,
        batch_size=cfg["train"]["batch_size"],
        shuffle=True,
        collate_fn=collate_fn,
    )

    model = STGDInterface(
        medvlm_path=cfg["model"]["medvlm_path"],
        grounding_dino_config=cfg["model"]["grounding_dino_config"],
        grounding_dino_ckpt=cfg["model"]["grounding_dino_ckpt"],
        hidden_dim=cfg["model"]["hidden_dim"],
        max_video_len=cfg["data"]["max_frames"],
        lora_r=cfg["model"]["lora_r"],
        lora_alpha=cfg["model"]["lora_alpha"],
    )

    print(f"Trainable params: {model.num_trainable_params():,}")
    print(f"Total params:     {model.num_total_params():,}")

    optimizer = torch.optim.AdamW(
        model.trainable_parameters(),
        lr=cfg["train"]["lr"],
        weight_decay=cfg["train"]["weight_decay"],
    )

    for epoch in range(cfg["train"]["epochs"]):
        model.train()
        total = 0.0
        for step, batch in enumerate(loader):
            video = batch["video"].cuda()
            text = batch["text"]
            targets = {
                "start": batch["start"].cuda(),
                "end": batch["end"].cuda(),
                "boxes": batch["boxes"].cuda(),
            }
            out = model(video, text)
            loss = stgd_loss(
                out, targets, T=video.shape[1],
                lambda_s=cfg["train"]["lambda_s"],
                lambda_e=cfg["train"]["lambda_e"],
                lambda_t=cfg["train"]["lambda_t"],
                lambda_box=cfg["train"]["lambda_box"],
                lambda_giou=cfg["train"]["lambda_giou"],
            )
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item()

            if step % 20 == 0:
                print(f"epoch {epoch} step {step} loss {loss.item():.4f}")

        print(f"=== epoch {epoch} avg loss {total / len(loader):.4f} ===")
        torch.save(
            {"model": model.state_dict()},
            f"st_gd_epoch{epoch}.pth",
        )


if __name__ == "__main__":
    main()