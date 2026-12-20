
import fitz
import pytest

from app.release_pdf import as_pdf


@pytest.mark.parametrize("audience", ["student", "instructor"])
def test_release_pdf_a4_paginates_preserves_math_and_separates_answers(audience):
    rows = [
        dict(
            id=i,
            stem=f"Item {i:02d}: A fare of ₹500 rises by 25%. Find 5 × 5 − 1 ≥ 0.",
            options=["10", "20", "24", "40"],
            unit="",
            key=2,
            steps=["PRIVATE WORKED STEP: 5² − 1 = 24.", "Check: 24 ≥ 0."],
        )
        for i in range(1, 41)
    ]
    with fitz.open(stream=as_pdf(rows, 17, audience), filetype="pdf") as doc:
        assert len(doc) > 1
        pages = [page.get_text() for page in doc]
        for page in doc:
            assert abs(page.rect.width - 595.28) < 1
            assert abs(page.rect.height - 841.89) < 1
        assert all("ATHENAPREP  /  QUANT STUDIO" in page for page in pages)
        assert all(str(i) + " / " + str(len(pages)) in page for i, page in enumerate(pages, 1))
    full = " ".join(pages)
    assert full.count("₹500") == 40
    assert full.count("5 × 5 − 1 ≥ 0") == 40
    assert "Item 40:" in full
    if audience == "student":
        assert "Student question sheet" in full
        assert "PRIVATE WORKED STEP" not in full and "Correct answer" not in full
    else:
        assert "Instructor answer sheet" in full
        assert full.count("Correct answer  /  C.  24") == 40
        assert full.count("PRIVATE WORKED STEP: 5² − 1 = 24.") == 40
