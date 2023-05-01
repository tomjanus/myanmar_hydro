## Container for geospatial model representations

This folder is meant to store geospatial information about the water resources models for Myanmar.

The models are stored in the `.geojson` format in separate subfolders, each for the river basin (model), i.e. **Salween**, **Sittaung**, and **Irrawaddy**.
The `.geojson` files can also be converted into an `.html` file using Python library `Folium`.

To generate the GeoJSON files and the interactive map of the models from those GeoJSON files, execute the following CLI command.
```sh
myanmar visualise-network
```

Information about how to install the package and how to use the command line interface (CLI) is provided in the main `README.md` file located in the package's root folder.
