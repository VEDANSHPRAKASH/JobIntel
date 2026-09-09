from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import AsyncIterator, Optional


@dataclass
class RawJob:
    
    external_id: str
    source: str
    title: str
    company: str = ""
    location: str = ""
    remote: bool = False
    description: str = ""
    url: str = ""
    tags: list[str] = field(default_factory=list)   # skill/keyword tags the source already provides
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    posted_at: Optional[datetime] = None


class BaseSource(ABC):
    name: str = "base"

    @abstractmethod
    async def fetch(self, cursor: Optional[str] = None) -> AsyncIterator[RawJob]:
        """
        Yield RawJob records. `cursor` (if provided) resumes from a previous
        run's checkpoint — for these two APIs that's a page offset.
        """
        raise NotImplementedError
