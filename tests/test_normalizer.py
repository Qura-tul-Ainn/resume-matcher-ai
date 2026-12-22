
import pytest

from src.matcher.taxonomy.normalizer import extract_skills


def test_nodejs_alias():
    result = extract_skills("I have experience with NodeJS")
    assert "nodejs" in result["canonical_skills"]


def test_node_js_alias():
    result = extract_skills("Node.js developer")
    assert "nodejs" in result["canonical_skills"]


def test_vue3_alias():
    result = extract_skills("Vue 3 developer")
    assert "vue.js" in result["canonical_skills"]


def test_cpp_punctuation():
    result = extract_skills("Experienced in C++")
    assert "cpp" in result["canonical_skills"]


def test_csharp_punctuation():
    result = extract_skills("Experienced in C#")
    assert "csharp" in result["canonical_skills"]


def test_dotnet_punctuation():
    result = extract_skills("Worked with .NET")
    assert "dotnet" in result["canonical_skills"]


def test_sklearn_alias():
    result = extract_skills("Used sklearn for ML")
    assert "scikit-learn" in result["canonical_skills"]


def test_python3_alias():
    result = extract_skills("Python3 developer")
    assert "python" in result["canonical_skills"]


def test_go_standalone():
    result = extract_skills("I know Go programming")
    assert "go" in result["canonical_skills"]


def test_go_not_in_google():
    result = extract_skills("Google Sheets and good leadership")
    assert "go" not in result["canonical_skills"]


def test_go_not_in_good():
    result = extract_skills("I have good communication skills")
    assert "go" not in result["canonical_skills"]


def test_r_not_in_react():
    result = extract_skills("I am a React developer")
    assert "r" not in result["canonical_skills"]
    assert "react" in result["canonical_skills"]


def test_r_standalone():
    result = extract_skills("I use R for statistical analysis")
    assert "r" in result["canonical_skills"]


def test_duplicate_skills_are_unique():
    result = extract_skills("Python, python3, PY")
    assert result["canonical_skills"] == ["python"]


def test_empty_text():
    result = extract_skills("")
    assert result == {
        "canonical_skills": [],
        "matched_aliases": [],
    }


def test_whitespace_text():
    result = extract_skills("   ")
    assert result["canonical_skills"] == []


def test_case_insensitive_matching():
    result = extract_skills("PYTHON AND NODEJS")
    assert "python" in result["canonical_skills"]
    assert "nodejs" in result["canonical_skills"]


def test_matched_aliases_are_returned():
    result = extract_skills("NodeJS and sklearn")
    assert "nodejs" in result["matched_aliases"]
    assert "sklearn" in result["matched_aliases"]


def test_canonical_skills_are_sorted():
    result = extract_skills("Python, Docker, React")
    assert result["canonical_skills"] == sorted(
        result["canonical_skills"]
    )


def test_non_string_input_raises_error():
    with pytest.raises(TypeError):
        extract_skills(None)


def test_unrelated_words_do_not_match():
    result = extract_skills(
        "Google Analytics, good teamwork and leadership"
    )
    assert result["canonical_skills"] == []
