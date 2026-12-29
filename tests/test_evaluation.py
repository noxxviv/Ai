from modules.evaluation import basic_response_check


def test_basic_response_check():
    result = basic_response_check("hello")
    assert result["non_empty"] is True
    assert result["under_10000_chars"] is True
