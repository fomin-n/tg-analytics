import numpy as np
from sklearn.decomposition import PCA
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.channel_window import ChannelWindow
from app.models.map_point import MapPoint

logger = get_logger(__name__)

PROJECTION_VERSION = "pca_v1"


def build_map(db: Session, window_type: str = "7d") -> int:
    """
    Fit PCA globally over all channel_window embeddings for the given window_type,
    then upsert map_points.

    Using a globally fitted PCA ensures coordinates are stable across dates —
    relative positions are preserved even as new windows are added.
    """
    windows = (
        db.query(ChannelWindow)
        .filter(ChannelWindow.window_type == window_type)
        .filter(ChannelWindow.embedding != None)  # noqa: E711
        .all()
    )

    if len(windows) < 2:
        logger.info(f"Not enough windows to project for {window_type} (need >=2, got {len(windows)})")
        return 0

    embeddings = np.array([w.embedding for w in windows], dtype=np.float32)

    n_components = min(2, embeddings.shape[0], embeddings.shape[1])
    pca = PCA(n_components=n_components, random_state=42)
    coords = pca.fit_transform(embeddings)

    # Pad to 2D if only 1 component
    if coords.shape[1] == 1:
        coords = np.hstack([coords, np.zeros((coords.shape[0], 1))])

    upserted = 0
    for window, (x, y) in zip(windows, coords):
        point = (
            db.query(MapPoint)
            .filter(MapPoint.channel_window_id == window.id)
            .filter(MapPoint.projection_model_version == PROJECTION_VERSION)
            .first()
        )
        if point is None:
            point = MapPoint(
                channel_window_id=window.id,
                projection_model_version=PROJECTION_VERSION,
                x=float(x),
                y=float(y),
            )
            db.add(point)
            upserted += 1
        else:
            point.x = float(x)
            point.y = float(y)

    db.commit()
    logger.info(f"Upserted {upserted} map points for {window_type} ({PROJECTION_VERSION})")
    return upserted


def build_all_windows_map(db: Session) -> None:
    for wt in ("1d", "7d", "30d"):
        build_map(db, window_type=wt)
