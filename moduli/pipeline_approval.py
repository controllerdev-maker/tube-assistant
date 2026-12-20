"""Small, side-effect-free rules for the YouTube upload approval gate."""


def upload_approval_pending(state: dict) -> bool:
    """Return True while a rendered video is waiting for explicit approval."""
    return bool(state.get("pending_video_approval") and not state.get("video_upload_approved"))
