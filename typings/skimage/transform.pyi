from typing import Any, Optional, Tuple, Union

from numpy.typing import NDArray

def rescale(
    image: NDArray[Any],
    scale: Union[float, Tuple[float, ...]],
    output_shape: Optional[Tuple[int, ...]] = None,
    order: int = 1,
    mode: str = "reflect",
    cval: float = 0,
    clip: bool = True,
    preserve_range: bool = False,
    anti_aliasing: bool = True,
    anti_aliasing_sigma: Optional[Union[float, Tuple[float, ...]]] = None,
    channel_axis: Optional[int] = None,
) -> NDArray[Any]: ...
