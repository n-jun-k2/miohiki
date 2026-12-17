"""LightFC-vit の重みと推論器の初期化。"""

from pathlib import Path

import lib
import torch
from lib.test.tracker.lightfc import lightFC
from lib.test.utils import TrackerParams
from lib.train.admin.local import EnvironmentSettings
from lib.train.admin.settings import Settings
from lib.train.admin.stats import AverageMeter, StatValue
from lib.utils.load import load_yaml


def create_tracker(checkpoint: str) -> lightFC:
    """公式重みから CUDA 用の追跡器を作る。

    Args:
        checkpoint: コンテナ内の学習済み重みのパス。

    Returns:
        初期フレームを待つ LightFC 追跡器。
    """
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU を利用できません")
    if not Path(checkpoint).is_file():
        raise FileNotFoundError(f"重みが見つかりません: {checkpoint}")
    lightfc_root = Path(lib.__file__).resolve().parent.parent
    cfg = load_yaml(str(lightfc_root / "experiments/lightfc/baseline_v1_release_backbone_tinyvit.yaml"))
    params = TrackerParams()
    params.cfg = cfg
    params.checkpoint = checkpoint
    params.template_factor = cfg.TEST.TEMPLATE_FACTOR
    params.template_size = cfg.TEST.TEMPLATE_SIZE
    params.search_factor = cfg.TEST.SEARCH_FACTOR
    params.search_size = cfg.TEST.SEARCH_SIZE
    with torch.serialization.safe_globals([AverageMeter, StatValue, Settings, EnvironmentSettings]):
        return lightFC(params, dataset_name=None)
