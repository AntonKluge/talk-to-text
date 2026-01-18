from typing import Any, Optional, Tuple, Union

from numpy import ndarray
from numpy.typing import NDArray

def structural_similarity(
    im1: NDArray[Any],
    im2: NDArray[Any],
    *,
    win_size: Optional[int] = None,
    gradient: bool = False,
    data_range: Optional[float] = None,
    channel_axis: Optional[int] = None,
    gaussian_weights: bool = False,
    full: bool = False,
    **kwargs: Any,
) -> Union[float, Tuple[float, ndarray[Any, Any]]]: ...

ssim = structural_similarity
