from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator


def _require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("时间必须包含时区信息")
    return value


AwareDatetime = Annotated[datetime, AfterValidator(_require_timezone)]
