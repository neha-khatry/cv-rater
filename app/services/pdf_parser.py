import io
import pdfplumber

def extract_text(file_bytes: bytes) -> str:
    pages = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            links = sorted(page.hyperlinks, key=lambda l: (l["top"], l["x0"]))
            cursor = 0
            for link in links:
                uri = link.get("uri")
                if not uri:
                    continue
                bbox = (
                    max(link["x0"], 0), max(link["top"], 0),
                    min(link["x1"], page.width), min(link["bottom"], page.height),
                )
                anchor = (page.crop(bbox).extract_text() or "").strip()
                idx = text.find(anchor, cursor) if anchor else -1
                if idx == -1:
                    continue
                end = idx + len(anchor)
                text = text[:end] + f" ({uri})" + text[end:]
                cursor = end + len(uri) + 3
            pages.append(text)
    return "\n".join(pages).strip()