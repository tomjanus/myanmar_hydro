""" """
from typing import Dict, List, Optional, ClassVar
from dataclasses import dataclass, field
import pathlib
import webbrowser
import folium
from folium import plugins
from folium.features import CustomIcon
from branca.element import Figure
import geojson
from myanmar_hydro.utils import get_package_file
from myanmar_hydro.app_logger import create_logger


dam_icon_image = get_package_file(
    "../../network_map/icons/dam_enfasse.png").as_posix()
turbine_icon_image = get_package_file(
    "../../network_map/icons/power-plant.png").as_posix()


# Create a logger
logger = create_logger(logger_name=__name__)


class GeoJSONLoader:
    """Class for saving geojson FeatureCollection objects to .geojson files"""
    @staticmethod
    def load(file_name: pathlib.Path) -> Optional[Dict]:
        """ """
        with open(file_name, 'r', encoding='utf-8') as f:
            data = geojson.load(f)
            return data
        return None


# Rivers style function
rivers_style_function = lambda x: {
    'color' :  'black',
    'opacity' : 0.50,
    'weight' : 2}

# Markers for GeoJson data
link_node_marker = folium.CircleMarker(
    radius=6,  # Radius in pixels
    weight=0,  # Outline weight
    fill_color='grey',
    fill_opacity=0.9)

input_node_marker = folium.CircleMarker(
    radius=6,  # Radius in pixels
    weight=0,  # Outline weight
    fill_color='green',
    fill_opacity=0.8)

output_node_marker = folium.CircleMarker(
    radius=6,  # Radius in pixels
    weight=0,  # Outline weight
    fill_color='orange',
    fill_opacity=0.8)

tooltip_style = """
    background-color: #F0EFEF;
    border: 1px solid grey;
    border-radius: 3px;
    box-shadow: 6px;
    """

popup_style = """
    background-color: #F0EFEF;
    border: 1px solid grey;
    border-radius: 6px;
    box-shadow: 6px;
    """

def reservoir_popup(feature_data: Dict) -> folium.Popup:
    """Dynamic popup creation for reservoir nodes"""
    _res_fields = [
        "name", "comment", "min_volume", "max_volume", "min_level", "max_level",
        "min_area", "max_area"]
    parsed_data = {}
    for field_ in _res_fields:
        try:
            parsed_data[field_] = feature_data[field_]
        except KeyError:
            parsed_data[field_] = "-"
    popup_text = folium.Html(
    """<!DOCTYPE html>
        <html>
        <head>
        <style>
        table {
        font-family: arial, sans-serif;
        border-collapse: collapse;
        width: 100%;
        }

        td, th {
        border: 1px solid #dddddd;
        text-align: left;
        padding: 8px;
        }

        tr:nth-child(even) {
        background-color: #dddddd;
        }
        </style>
        </head>
        """
        +
        f"""
        <body>

        <h2>{parsed_data['name']}</h2>

        <table>
        <tr>
            <td><b>Comment</b></td>
            <td>{parsed_data["comment"]}</td>
            <td>-</td>
        </tr>
        <tr>
            <td><b>Min Volume</b></td>
            <td>{parsed_data["min_volume"]}</td>
            <td>Mm3</td>
        </tr>
        <tr>
            <td><b>Max Volume</b></td>
            <td>{parsed_data["max_volume"]}</td>
            <td>Mm3</td>
        </tr>
        <tr>
            <td><b>Min Level</b></td>
            <td>{parsed_data["min_level"]}</td>
            <td>m</td>
        </tr>
        <tr>
            <td><b>Max Level</b></td>
            <td>{parsed_data["max_level"]}</td>
            <td>m</td>
        </tr>
        <tr>
            <td><b>Min Area</b></td>
            <td>{parsed_data["min_area"]}</td>
            <td>km2</td>
        </tr>
        <tr>
            <td><b>Max Area</b></td>
            <td>{parsed_data["max_area"]}</td>
            <td>km2</td>
        </tr>
        </table>
        </body>
        </html>""", script=True) 
    return folium.Popup(popup_text, max_width=800, style=popup_style)


def reservoir_tooltip(feature_data: Dict) -> folium.Tooltip:
    """Dynamic tooltip creation for reservoir nodes"""
    tooltip = folium.Tooltip(
        text=f"<b>Reservoir </b>{feature_data['name']}")
    return tooltip
     

def turbine_popup(feature_data: Dict) -> folium.Popup:
    """Dynamic popup creation for turbine nodes"""
    _fields = [
        "name", "turbine_capacity", "turbine_efficiency", "turbine_elevation"]
    parsed_data = {}
    for field_ in _fields:
        try:
            parsed_data[field_] = feature_data[field_]
        except KeyError:
            parsed_data[field_] = " "
    popup_text = folium.Html(
    """<!DOCTYPE html>
        <html>
        <head>
        <style>
        table {
        font-family: arial, sans-serif;
        border-collapse: collapse;
        width: 100%;
        }

        td, th {
        border: 1px solid #dddddd;
        text-align: left;
        padding: 8px;
        }

        tr:nth-child(even) {
        background-color: #dddddd;
        }
        </style>
        </head>
        """
        +
        f"""
        <body>

        <h2>{parsed_data['name']}</h2>

        <table>
        <tr>
            <td><b>Turbine capacity</b></td>
            <td>{parsed_data["turbine_capacity"]}</td>
            <td>MW</td>
        </tr>
        <tr>
            <td><b>Turbine Elevation</b></td>
            <td>{parsed_data["turbine_elevation"]}</td>
            <td>m</td>
        </tr>
        <tr>
            <td><b>Turbine Efficiency</b></td>
            <td>{parsed_data["turbine_efficiency"]}</td>
            <td>-</td>
        </tr>
        </table>
        </body>
        </html>""", script=True)
    return folium.Popup(popup_text, max_width=800, style=popup_style)
     

def turbine_tooltip(feature_data: Dict) -> folium.Tooltip:
    """Dynamic tooltip creation for turbine nodes"""
    tooltip = folium.Tooltip(
        text=f"<b>Turbine </b>{feature_data['name']}")
    return tooltip


@dataclass
class MyanmarModelMapMaker:
    """Class for making a map of all Myanmar Water Resources Models"""
    show_minimap: bool = False
    mya_map: folium.Map = field(init=False, repr=False)
    map_layers: ClassVar[List[str]] = [
        'Open Street Map', 'Stamen Terrain', 'Stamen Toner']
    basin_data: ClassVar[Dict] = {
        "Salween":
            {"folder": "../../network_map/Salween", "subgroup": None},
        "Sittaung":
            {"folder": "../../network_map/Sittaung", "subgroup": None},
        "Irrawaddy":
            {"folder": "../../network_map/Irrawaddy", "subgroup": None}
        }
    
    def __post_init__(self):
        self.mya_map = folium.Map(
            location=[21.4, 96.1], zoom_start=6, min_zoom=5,
            max_zoom=13, control_scale=True)
        
    def make(self) -> Figure:
        """Make map of the Burmese water resources system"""
        fig = Figure(width='100%')
        fig.add_child(self.mya_map)
        fig = self.mya_map
        # Add tiles to map
        for layer in self.map_layers:
            folium.raster_layers.TileLayer(layer).add_to(self.mya_map)
        # Add feature groups
        all_basins = folium.FeatureGroup(name='All Basins')
        self.mya_map.add_child(all_basins)
        for basin_name, basin_data in self.basin_data.items():
            subgroup = folium.plugins.FeatureGroupSubGroup(all_basins, basin_name)
            basin_data['subgroup'] = subgroup
            self.mya_map.add_child(subgroup)
        # Create maps
        for basin_name, basin_data in self.basin_data.items():
            # Get paths to model components
            edges_path = get_package_file(basin_data['folder']) / 'edges.geojson'
            link_nodes_path = \
                get_package_file(basin_data['folder']) / 'link_nodes.geojson'
            input_nodes_path = \
                get_package_file(basin_data['folder']) / 'input_nodes.geojson'
            output_nodes_path = \
                get_package_file(basin_data['folder']) / 'output_nodes.geojson'
            turbine_nodes_path = \
                get_package_file(basin_data['folder']) / 'turbine_nodes.geojson'
            storage_nodes_path = \
                get_package_file(basin_data['folder']) / 'storage_nodes.geojson'
            # Add model components to map
            subgroup = basin_data['subgroup']
            # Add edges
            folium.GeoJson(
                data=GeoJSONLoader.load(edges_path), 
                name="Network edges",
                style_function=rivers_style_function).add_to(subgroup)
            # Add turbine nodes
            turbines = GeoJSONLoader.load(turbine_nodes_path)
            if turbines is not None:
                for feature in turbines['features']:
                    geometry = feature['geometry']
                    properties = feature['properties']
                    lon, lat = geometry['coordinates']
                    icon_custom = CustomIcon(
                        turbine_icon_image,
                        icon_size=(32, 32),
                        icon_anchor=(16, 16),
                        popup_anchor=(0, 0))
                    marker = folium.map.Marker(
                        [lat, lon], icon=icon_custom,
                        popup=turbine_popup(properties),
                        tooltip=turbine_tooltip(properties))
                    subgroup.add_child(marker)
            # Add reservoir nodes
            reservoirs = GeoJSONLoader.load(storage_nodes_path)
            if reservoirs is not None:
                for feature in reservoirs['features']:
                    geometry = feature['geometry']
                    properties = feature['properties']
                    lon, lat = geometry['coordinates']
                    icon_custom = CustomIcon(
                        dam_icon_image,
                        icon_size=(42, 42),
                        icon_anchor=(18, 18),
                        popup_anchor=(0, 0))
                    marker = folium.map.Marker(
                        [lat, lon], icon=icon_custom,  
                        popup=reservoir_popup(properties),
                        tooltip=reservoir_tooltip(properties))
                    subgroup.add_child(marker)
            # Add link nodes
            folium.GeoJson(
                GeoJSONLoader.load(link_nodes_path),
                name="Link nodes",
                popup=folium.GeoJsonPopup(
                    fields=['name'],
                    aliases=["Name"],
                    style=popup_style,
                    localize=True,
                    labels=True),
                tooltip=folium.GeoJsonTooltip(
                    fields=["name"],
                    aliases=["Link"],
                    style=tooltip_style,
                    localize=True,
                    sticky=False,
                    labels=True,
                    max_width=800),
                marker=link_node_marker).add_to(subgroup)
            # Add input nodes
            folium.GeoJson(
                GeoJSONLoader.load(input_nodes_path),
                name="Input nodes",
                popup=folium.GeoJsonPopup(
                    fields=['name'],
                    aliases=["Name"],
                    style=popup_style,
                    localize=True,
                    labels=True),
                tooltip=folium.GeoJsonTooltip(
                    fields=["name"],
                    aliases=["Input"],
                    style=tooltip_style,
                    localize=True,
                    sticky=False,
                    labels=True,
                    max_width=800),
                marker=input_node_marker).add_to(subgroup)           
            # Add output nodes
            folium.GeoJson(
                GeoJSONLoader.load(output_nodes_path),
                name="Output nodes",
                popup=folium.GeoJsonPopup(
                    fields=['name', 'comment'],
                    aliases=["Name", "Comment"],
                    style=popup_style,
                    localize=True,
                    labels=True),
                tooltip=folium.GeoJsonTooltip(
                    fields=["name"],
                    aliases=["Output"],
                    style=tooltip_style,
                    localize=True,
                    sticky=False,
                    labels=True,
                    max_width=800),
                marker=output_node_marker).add_to(subgroup)
        
        if self.show_minimap:
            # plugin for mini map
            minimap = plugins.MiniMap(toggle_display=True)
            # add minimap to map
            self.mya_map.add_child(minimap)
        
        # Add full screen button and layer control
        plugins.Fullscreen(position='topright').add_to(self.mya_map)
        folium.LayerControl(collapsed=False).add_to(self.mya_map)
        return fig


def visualise_networks(show: bool) -> None:
    """Visualise all Myanmar's water resources networks"""
    MAP_FILE = "../../network_map/myanmar_model_map.html"
    map_path = get_package_file(MAP_FILE)
    logger.info("Creating map...")
    map_maker = MyanmarModelMapMaker()
    fig = map_maker.make()
    logger.info("Saving map to %s", map_path.as_posix())
    fig.save(map_path)
    if show:
        webbrowser.open(map_path.as_posix())


if __name__ == "__main__":
    visualise_networks(show=True)