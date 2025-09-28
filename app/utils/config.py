from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any
import yaml


@dataclass
class AppConfig:
    image_path: Path | None = None
    algorithm: str = "default"
    parameters: dict[str, Any] = field(default_factory=dict)
    display_columns: list[str] = field(default_factory=list)


def _path_representer(dumper: yaml.Dumper, data: Path):
    return dumper.represent_str(str(data))


def _path_constructor(loader: yaml.Loader, node: yaml.Node) -> Path:
    return Path(loader.construct_scalar(node))


yaml.add_representer(Path, _path_representer)
yaml.add_constructor('!path', _path_constructor)


def load_config_from_yaml(path: Path) -> AppConfig:
    with path.open('r', encoding='utf-8') as f:
        raw = yaml.safe_load(f) or {}
    cfg = AppConfig()
    if 'image_path' in raw and raw['image_path']:
        cfg.image_path = Path(raw['image_path'])
    cfg.algorithm = raw.get('algorithm', cfg.algorithm)
    cfg.parameters = dict(raw.get('parameters', {}))
    cfg.display_columns = list(raw.get('display_columns', []))
    return cfg


def save_config_to_yaml(cfg: AppConfig, path: Path) -> None:
    data = asdict(cfg)
    if data.get('image_path') is not None:
        data['image_path'] = str(data['image_path'])
    with path.open('w', encoding='utf-8') as f:
        yaml.safe_dump(data, f, sort_keys=False)


