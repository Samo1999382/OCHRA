"""
STVG dataset loader for HC-STVG / VidSTG.
"""
import os
import json
import torch
import torch.nn.functional as F
from torch.utils.data import Dataset
from torchvision import transforms
from PIL import Image


class STVGDataset(Dataset):
    def __init__(
        self,
        root: str,
        split: str = "train",
        max_frames: int = 64,
        image_size: int = 800,
    ):
        self.root = root
        self.split = split
        self.max_frames = max_frames
        self.image_size = image_size

        ann_path = os.path.join(root, f"{split}.json")
        with open(ann_path, "r") as f:
            self.data = json.load(f)

        self.tf = transforms.Compose([
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])

    def __len__(self):
        return len(self.data)

    def _load_frames(self, video_path: str):
        frame_dir = os.path.join(self.root, video_path)
        files = sorted(os.listdir(frame_dir))[: self.max_frames]
        frames = []
        for f in files:
            img = Image.open(os.path.join(frame_dir, f)).convert("RGB")
            frames.append(self.tf(img))
        # pad / truncate to max_frames
        if len(frames) < self.max_frames:
            pad = [frames[-1]] * (self.max_frames - len(frames))
            frames.extend(pad)
        frames = torch.stack(frames)  # (T, 3, H, W)
        return frames

    def __getitem__(self, idx):
        item = self.data[idx]
        frames = self._load_frames(item["video"])
        T = frames.shape[0]
        return {
            "video": frames,                                      # (T,3,H,W)
            "text": item["caption"],
            "start": int(item["start_frame"]),
            "end": int(item["end_frame"]),
            "boxes": torch.tensor(item["bboxes"], dtype=torch.float32),  # (T,4)
        }


def collate_fn(batch):
    videos = torch.stack([b["video"] for b in batch])             # (B,T,3,H,W)
    texts = [b["text"] for b in batch]
    starts = torch.tensor([b["start"] for b in batch])
    ends = torch.tensor([b["end"] for b in batch])
    boxes = torch.stack([b["boxes"] for b in batch])              # (B,T,4)
    return {
        "video": videos,
        "text": texts,
        "start": starts,
        "end": ends,
        "boxes": boxes,
    }