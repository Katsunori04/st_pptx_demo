import base64
import os
import sys


def b64_img(png_bytes: bytes) -> str:
    """PNG bytes を data URI に変換する。"""
    encoded = base64.b64encode(png_bytes).decode()
    return f"data:image/png;base64,{encoded}"


def html_to_pdf(html: str) -> bytes:
    """WeasyPrint で HTML を PDF bytes に変換する。"""
    # macOS + Homebrew 環境で WeasyPrint がネイティブライブラリを見つけられるようにする
    if sys.platform == "darwin":
        fallback = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
        homebrew_lib = "/opt/homebrew/lib"
        if homebrew_lib not in fallback:
            os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = (
                f"{homebrew_lib}:{fallback}" if fallback else homebrew_lib
            )
    import weasyprint

    return weasyprint.HTML(string=html).write_pdf()
