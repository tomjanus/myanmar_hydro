""" """
from typing import Tuple, List, Optional
from enum import Enum, unique
import numpy as np
from scipy.interpolate import interp1d


@unique
class Months(Enum):
    JAN = 1
    FEB = 2
    MAR = 3
    APR = 4
    MAY = 5
    JUN = 6
    JUL = 7
    AUG = 8
    SEP = 9
    OCT = 10
    NOV = 11
    DEC = 12


@unique
class Crop(Enum):
    SUMMER_RICE = 0  # Summer rice/paddy
    MONSOON_RICE = 1  # Monsoon rice/paddy
    SMALL_VEG = 2  # Small vegetables
    SESAME = 3  # Sesame
    GREEN_GRAM = 4  # Green gram
    PULSES = 5  # Pulses
    CHICKPEA = 6  # Chickpea
    BLACK_GRAM = 7  # Black gram
    GROUNDNUT = 8  # Ground nut / peanut
    BEAN = 9  # Beans
    WHEAT = 10  # Wheat
    SUNFLOWER = 11  # Sun flower
    RAPESEED = 12  # Rape seed / mustard seed
    MAIZE = 13  # Maize
    SOYBEAN = 14  # Soy bean
    POTATO = 15  # Potato


def circular(iter_list: List, start_index: Optional[int] = None):
    """Generator allowing to iterate a list in a circular manner starting from
    a given item (index)"""
    if start_index is not None:
        iter_list = iter_list[start_index-1:] + iter_list[:start_index-1]
    while True:
        for item in iter_list:
            yield item


def interpolate_Kc(
        months: int, Kc_vec: Tuple[float, float, float]) -> List[float]:
    """ Takes a vector of three Kc values - start, mid, end and calculates a vector
        of Kc values for a number of items other than 3 """
    x_s = np.linspace(0, 1, num=len(Kc_vec))
    xs_new = np.linspace(0, 1, num=months)
    f_interp = interp1d(x_s, Kc_vec)
    return f_interp(xs_new)
