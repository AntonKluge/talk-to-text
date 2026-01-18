# Stubs for diskcache

from typing import Any, Iterator, Optional, Tuple

class Cache:
    def __init__(
        self,
        directory: Optional[str] = None,
        timeout: float = 60,
        size_limit: int = 2**30,
        **settings: Any,
    ) -> None: ...
    def __enter__(self) -> "Cache": ...
    def __exit__(self, *exc_info: Any) -> None: ...
    def __getitem__(self, key: Any) -> Any: ...
    def __setitem__(self, key: Any, value: Any) -> None: ...
    def __delitem__(self, key: Any) -> None: ...
    def __contains__(self, key: Any) -> bool: ...
    def __iter__(self) -> Iterator[Any]: ...
    def __len__(self) -> int: ...
    def add(
        self,
        key: Any,
        value: Any,
        expire: Optional[float] = None,
        read: bool = False,
        tag: Optional[str] = None,
        retry: bool = False,
    ) -> bool: ...
    def get(
        self,
        key: Any,
        default: Optional[Any] = None,
        read: bool = False,
        expire_time: bool = False,
        tag: bool = False,
        retry: bool = False,
    ) -> Any: ...
    def set(
        self,
        key: Any,
        value: Any,
        expire: Optional[float] = None,
        read: bool = False,
        tag: Optional[str] = None,
        retry: bool = False,
    ) -> bool: ...
    def delete(self, key: Any, retry: bool = False) -> bool: ...
    def pop(
        self,
        key: Any,
        default: Optional[Any] = None,
        retry: bool = False,
    ) -> Any: ...
    def clear(self) -> int: ...
    def close(self) -> None: ...
    @property
    def stats(self) -> Tuple[int, int, int, int]: ...

def memoize(
    cache: Cache,
    name: Optional[str] = None,
    typed: bool = False,
    expire: Optional[float] = None,
    tag: Optional[str] = None,
    retry: bool = False,
) -> Any: ...
