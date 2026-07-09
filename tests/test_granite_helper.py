from utils.granite_helper import _normalize_watsonx_url, _validate_url


def test_normalizes_dai_region_endpoint_to_saas_endpoint():
    assert _normalize_watsonx_url("https://au-syd.dai.cloud.ibm.com") == "https://au-syd.ml.cloud.ibm.com"


def test_rejects_unknown_endpoint():
    assert _validate_url("https://example.invalid") is not None
