import pytest
from hypothesis import (
    given,
    strategies as st,
)

from data_pipeline import (
    DataProcessor,
    DataStream,
    Log,
    LogProcessor,
    NumericProcessor,
    TextProcessor,
    is_int_or_float_but_not_bool,
    is_int_or_float_list,
    is_log,
    is_log_list,
    is_str_list,
)


@given(st.integers(), st.floats())
def test_is_int_or_float_but_not_bool(x, y):
    assert is_int_or_float_but_not_bool(x)
    assert is_int_or_float_but_not_bool(y)


@given(
    st.booleans()
    | st.complex_numbers()
    | st.decimals()
    | st.fractions()
    | st.text()
    | st.characters()
    | st.binary()
)
def test_is_int_or_float_but_not_bool_invalid(val):
    assert not is_int_or_float_but_not_bool(val)


@given(st.iterables(st.integers() | st.floats()))
def test_is_int_or_float_list(val):
    assert is_int_or_float_list(val)


@given(
    st.iterables(
        st.booleans()
        | st.complex_numbers()
        | st.decimals()
        | st.fractions()
        | st.text()
        | st.characters()
        | st.binary(),
        min_size=1,
    )
)
def test_is_int_or_float_list_invalid(val):
    assert not is_int_or_float_list(val)


@given(st.iterables(st.text() | st.characters()))
def test_is_str_list(val):
    assert is_str_list(val)


@given(
    st.iterables(
        st.booleans()
        | st.integers()
        | st.floats()
        | st.complex_numbers()
        | st.decimals()
        | st.fractions()
        | st.binary(),
        min_size=1,
    )
)
def test_is_str_list_invalid(val):
    assert not is_str_list(val)


@given(st.dictionaries(keys=st.text(), values=st.text()))
def test_is_log_invalid(val):
    assert not is_log(val)


@given(st.from_type(Log))
def test_is_log_valid(val):
    assert is_log(val)


@given(st.iterables(st.from_type(Log)))
def test_is_log_list_valid(val):
    assert is_log_list(val)


NUM_NUMERIC = 4
NUM_TEXT = 3
NUM_LOG = 2
random_list = st.builds(
    lambda a, b, c, d, e: a + b + c + d + e,
    st.lists(st.booleans() | st.lists(st.booleans())),
    st.lists(
        st.integers()
        | st.floats()
        | st.lists(st.integers() | st.floats(), min_size=1),
        min_size=NUM_NUMERIC,
        max_size=NUM_NUMERIC,
    ),
    st.lists(
        st.text() | st.lists(st.text(), min_size=1),
        min_size=NUM_TEXT,
        max_size=NUM_TEXT,
    ),
    st.lists(
        (st.from_type(Log)) | st.lists(st.from_type(Log), min_size=1),
        min_size=NUM_LOG,
        max_size=NUM_LOG,
    ),
    st.lists(st.dictionaries(keys=st.text(), values=st.text())),
).flatmap(st.permutations)


@given(random_list)
def test_numeric_processor(data):
    processor = NumericProcessor()
    count = 0
    for item in data:
        if processor.validate(item):
            if isinstance(item, list):
                count += len(item) - 1
            processor.ingest(item)
        else:
            with pytest.raises(ValueError):
                processor.ingest(item)
    assert len(processor._list) == NUM_NUMERIC + count


@given(random_list)
def test_text_processor(data):
    processor = TextProcessor()
    count = 0
    for item in data:
        if processor.validate(item):
            if isinstance(item, list):
                count += len(item) - 1
            processor.ingest(item)
        else:
            with pytest.raises(ValueError):
                processor.ingest(item)
    assert len(processor._list) == NUM_TEXT + count


@given(random_list)
def test_log_processor(data):
    processor = LogProcessor()
    count = 0
    for item in data:
        if processor.validate(item):
            if isinstance(item, list):
                count += len(item) - 1
            processor.ingest(item)
        else:
            with pytest.raises(ValueError):
                processor.ingest(item)
    assert len(processor._list) == NUM_LOG + count


@given(random_list)
def test_data_stream_no_processors(data):
    stream = DataStream()
    stream.process_stream(data)
    assert stream._stream == data


@pytest.mark.parametrize(
    ("processor_type", "count"),
    [
        ("Numeric", NUM_NUMERIC),
        ("Text", NUM_TEXT),
        ("Log", NUM_LOG),
    ],
)
@given(data=random_list)
def test_data_stream_processor(processor_type, count, data):
    processor: DataProcessor
    match processor_type:
        case "Numeric":
            processor = NumericProcessor()
        case "Text":
            processor = TextProcessor()
        case "Log":
            processor = LogProcessor()
        case _:
            raise ValueError
    stream = DataStream()
    stream.register_processor(processor)
    stream.process_stream(data)

    assert stream._stream == data
    extra_items = sum(
        len(item) - 1
        for item in data
        if isinstance(item, list) and processor.validate(item)
    )
    assert len(processor._list) == count + extra_items
