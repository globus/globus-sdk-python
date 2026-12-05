import copy
import dataclasses

import pytest

from globus_sdk.testing import get_response_set
from globus_sdk.transport.representation_providers import RequestsRepresentationProvider

# We're going to build a tree-like data structure to encode.
# We want each test to handle a workload that is sufficient so that small tests are less
# sensitive to noise. Therefore, we set a floor for the number of units of work, where
# each unit is an object (a dict, list, etc).
MIN_UNITS_OF_WORK_PER_BENCHMARK = 1_000


@dataclasses.dataclass
class NestedEncodingParam:
    """
    A parameter to nested encoding benchmarks.

    It can be thought of as a "benchmarking scenario".
    """

    width: int
    depth: int

    @property
    def units_of_work(self) -> int:
        if self.width == 1:
            return self.depth
        return self.width**self.depth

    @property
    def repeats(self) -> int:
        """The number of repeats per benchmark run, to de-noise."""
        return max(1, MIN_UNITS_OF_WORK_PER_BENCHMARK // self.units_of_work)

    def generate_object(self) -> object:
        data = {}
        for _ in range(self.depth):
            data = {
                # significant optimization: if we're building something really deep with
                # width=1 we don't need to deepcopy
                f"nested{i}": data if self.width == 1 else copy.deepcopy(data)
                for i in range(self.width)
            }
        return data

    def __str__(self) -> str:
        """The param as seen in test IDs. It encodes size and repeats."""
        return f"{self.width}w-{self.depth}d-x{self.repeats}"


@pytest.mark.parametrize(
    "scenario",
    (
        # Note that the expected number of objects is roughly "WIDTH raised to DEPTH"
        # so relatively modest numbers like 5x10 = 5 to the 10th = 9.7 million.
        # Be careful to build wide-but-shallow or deep-but-narrow trees.
        NestedEncodingParam(1, 1),
        NestedEncodingParam(5, 1),
        NestedEncodingParam(1, 5),
        NestedEncodingParam(1, 1000),
        NestedEncodingParam(5, 5),
        NestedEncodingParam(10, 5),
    ),
    ids=str,
)
def test_deeply_nested_object_encoding(benchmark, scenario):
    """
    Benchmark the behavior of the encoder which strips out MISSING sentinels.

    It needs to be benchmarked on a variety of data shapes to ensure benchmarks are
    sensitive to decisions which only impact wide or deep objects.
    """
    data = scenario.generate_object()
    n = scenario.repeats

    provider = RequestsRepresentationProvider()
    method = "POST"
    url = "https://example.api.globus.org/foo"
    params = {}
    headers = {}

    def _encode_n_times():
        for _ in range(n):
            provider.encode(method, url, params, data, headers)

    benchmark(_encode_n_times)


# Use known response objects as "typical" JSON blobs.
# These aren't a perfect representative sample, but they're more realistically similar
# to request data than fully synthetic object graphs.
@pytest.mark.parametrize(
    "response_lookup_path",
    (
        "auth.get_consents",
        "transfer.create_tunnel",
        "flows.get_run_logs",
    ),
)
def test_typical_object_encoding(benchmark, response_lookup_path):
    response_set = get_response_set(response_lookup_path)
    data = response_set.lookup("default").json

    provider = RequestsRepresentationProvider()
    method = "POST"
    url = "https://example.api.globus.org/foo"
    params = {}
    headers = {}

    benchmark(provider.encode, method, url, params, data, headers)
