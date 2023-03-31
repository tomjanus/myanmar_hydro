""" Code for adding coordinates to nodes that do not have coordinates """
from __future__ import annotations
from typing import List, Optional, Union
from dataclasses import dataclass
import math
import random

T = Union[int, float]
EARTH_RADIUS = 6_378_137  # METRES


class GeoDivisionException(Exception):
    """ """
    def __init__(self, message="Invalid divisor type") -> None:
        """ """
        self.message = message
        super().__init__(self.message)


class GeoMultiplicationException(Exception):
    """ """
    def __init__(self, message="Invalid divisor type") -> None:
        """ """
        self.message = message
        super().__init__(self.message)


@dataclass
class Coordinate:
    """ """
    longitude: float
    latitude: float
    
    def __add__(self, coord_two: Coordinate) -> Coordinate:
        """ """
        longitude = self.longitude + coord_two.longitude
        latitude = self.latitude + coord_two.latitude
        return Coordinate(longitude, latitude)
    
    def __sub__(self, coord_two: Coordinate) -> Coordinate:
        """ """
        longitude = self.longitude - coord_two.longitude
        latitude = self.latitude - coord_two.latitude
        return Coordinate(longitude, latitude)
    
    def __truediv__(self, other: T) -> Coordinate:
        """ """
        if not isinstance(other, (int, float)):
            raise GeoDivisionException
        return Coordinate(self.longitude / other, self.latitude / other)
    
    def __mul__(self, other: T) -> Coordinate:
        """ """
        if not isinstance(other, (int, float)):
            raise GeoMultiplicationException
        return Coordinate(self.longitude * other, self.latitude * other)
    
    @staticmethod
    def random_degree() -> float:
        """Get a random angle in degrees"""
        return float(random.randint(0, 360))

    @classmethod
    def from_list(cls, coord_list: List[float, float]) -> Coordinate:
        """ """
        return cls(coord_list[0], coord_list[1])
    
    def to_list(self) -> List[float, float]:
        """ """
        return [self.longitude, self.latitude]

    def offset_polar(
            self, radius_m: float, theta_deg: float, 
            inplace: bool = False) -> Coordinate:
        """A simplified method only for visualisation purposes. In order to
        derive correct offsets and coordinates, please refer to 
        https://pypi.org/project/haversine/"""
        theta_rad: float = theta_deg * math.pi/180.0
        x_offset_m: float = radius_m * math.cos(theta_rad)
        y_offset_m: float = radius_m * math.sin(theta_rad)
        offset_lat = y_offset_m/EARTH_RADIUS * 180/math.pi
        offset_lon = x_offset_m/EARTH_RADIUS * 180/math.pi
        
        new_lon = self.longitude + offset_lon
        new_lat = self.latitude + offset_lat
        if inplace:
            self.longitude = new_lon
            self.latitude = new_lat
        return Coordinate(new_lon, new_lat)


@dataclass
class Segment:
    """ """
    start: Coordinate
    end: Coordinate
        
    def __mul__(self, other: T) -> Segment:
        """ """
        if not isinstance(other, (int, float)):
            raise GeoMultiplicationException
        return Segment(self.start, self.start + self.d_xy * other)

    def __truediv__(self, other: T) -> Segment:
        """ """
        if not isinstance(other, (int, float)):
            raise GeoDivisionException
        return Segment(self.start, self.start + self.d_xy / other)
    
    @property
    def length(self) -> float:
        """ """
        return math.sqrt(
            self.d_xy.longitude**2 + self.d_xy.latitude**2)
    
    @property
    def d_xy(self) -> Coordinate:
        """ """
        return self.end - self.start
    
    def dotproduct(self, other) -> float:
        """ """
        return self.d_xy.longitude * other.d_xy.longitude + \
            self.d_xy.latitude * other.d_xy.latitude
    
    @property
    def mid_point(self) -> Coordinate:
        """ """
        return (self.start + self.end) / 2
    
    def angle(self, inv: bool = False) -> float:
        """Returns angle in degrees of a vector defined with start and end
        """
        delta_coord = self.start - self.end
        angle_deg = math.degrees(
            math.atan(delta_coord.latitude / delta_coord.longitude))
        if inv:
            angle_deg = - angle_deg
        return angle_deg
    
    def normalize(self) -> Segment:
        """ """
        return self/self.length
    
    def set_length(self, segment_length: T) -> Segment:
        """ """
        return self.normalize() * segment_length
    
    def perpendicular(
            self, 
            start_point: Optional[Coordinate] = None,
            normalize: bool = False) -> Segment:
        """ """
        if not start_point:
            start_point = self.mid_point
        d_xy = Coordinate(-self.d_xy.latitude, self.d_xy.longitude)
        perp_segment = Segment(start_point, start_point + d_xy)
        if normalize is True:
            perp_segment = perp_segment.normalize()
        return perp_segment


if __name__ == "__main__":
    """ """
    
    def test_coordinates():
        """ """
        coord_input = Coordinate.from_list([97.4008, 19.5621])
        print(coord_input)
        offset_1 = {'radius_m': 0.0, 'theta_deg': 200.0}
        print(coord_input.offset_polar(**offset_1))
        offset_2 = {'radius_m': 7_000, 'theta_deg': 60}
        print(coord_input.offset_polar(**offset_2))

    def test_segments():
        """ """
        coord1 = Coordinate.from_list([97.4008, 19.5621])
        coord2 = Coordinate.from_list([98.4008, 17.5621])
        seg1 = Segment(coord1, coord2)
        print(seg1)
        print(seg1.perpendicular(start_point=coord1))
        coord3 = Coordinate.from_list([0, 0])
        coord4 = Coordinate.from_list([2, 1])
        seg2 = Segment(coord3, coord4)
        seg_perp_norm = seg2.perpendicular(start_point=coord3).set_length(1)
        print(seg_perp_norm.length)
    
    test_coordinates()
    test_segments()