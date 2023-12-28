<div id="top"></div>

<!-- PROJECT LOGO -->
<p align="center">
    <img alt="myanmar_hydro-logo" height="150" src="https://user-images.githubusercontent.com/8837107/228686968-226061fd-eaf7-493f-afb7-00a46055d71c.png"/>
</p>

<!-- ABOUT THE PROJECT -->
## About The Library
*Myanmar HYDRO* is a collection of models developed in the generalized network resource allocation model [Pywr](https://github.com/pywr/pywr) describing water resources in Myanmar. The models cover three major river basins in Myanmar:
* Irrawaddy and Chindwin
* Salween
* Sittaung

Each model describes two major water-management components: hydroelectric reservoir management and water management for agricultural purposes. The simulation environment allows to run the model from within Python scripts as well as from Command Line Interface (CLI). The models can be simulated for the duration of past 40 years using historical inputs as well as for the next 100 years using climate projection with 30 different climate change projection scenarios. Inputs to the model are:
* Catchment flows
* Evapotranspiration timeseries at the locations of reservoirs and agricultural demands
* Rainfall timeseries at the locations of reservoirs and agricultural demands

The models are simulated at a weekly (7 days) time step.

The topology and the most important parameters of the model and its components are visualised in [https://tomjanus.github.io/mya_map/](https://tomjanus.github.io/mya_map/). A snapshot of the model map is shown below. 
<p align="center">
    <a href="https://tomjanus.github.io/mya_map/" target="_blank" rel="noopener noreferrer"><img alt="myanmar_hydro-map" width="650" src="https://user-images.githubusercontent.com/8837107/235601567-eea935ba-babc-45fd-ad59-e523a01642f5.gif"/></a></p>

<p align="right">(<a href="#top">back to top</a>)</p>

### Model calibration - HP

The models were compared against annual hydropower production estimates from IFC using historical flow time-series - see the [SEA of the Hydropower Sector in Myanmar Resources Page](https://www.ifc.org/en/insights-reports/2018/sea-of-the-hydropower-sector-in-myanmar-resources-page).
The comparison of annual HP production figures is shown below:
![annual_power_gen](https://github.com/tomjanus/myanmar_hydro/assets/8837107/2e71c73f-923d-45aa-9ad1-bf9d6aa73588)
The values align pretty well with occasional larger discrepancies which were not rectified because we were not sure about the accurracy of the data and the extent of modelling performed by the IFC. We therefore arrived at the "best guess" given the information provided by the IFC report, data from other sources and our own hydrological modelling.
The plant factors from our model and from IFC data are shown below.
![plant_factors](https://github.com/tomjanus/myanmar_hydro/assets/8837107/cd002802-8cbe-41f4-9884-f89f87fe9529)
Similarly to annual power generation figures, plant factor estimates align well with the IFC data.

We also compared the firm power estimates from our model against IFC. The results are summarised in the figure below.
![firm_power](https://github.com/tomjanus/myanmar_hydro/assets/8837107/cd2b6d65-5292-437b-8d54-085cbb8c55c3)
Here we can see that IFC is more optimistic with regards to firm power produced by the hydroelectric units. Our modelling efforts show that the amount of firm power is generally much less than the IFC estimates show due to the variability of the river flows between the dry and wet periods resulting in seasonal emptying of reservoirs, in particular the ones with smaller residence times.
This is particularly visible in the figure below that shows firm power as a fraction of installed capacity.
![firm_power_frac](https://github.com/tomjanus/myanmar_hydro/assets/8837107/c1c844b8-8ea9-4a56-a94b-0e9019d4d8c7)

Similar observations to ours were reported in [https://www.sciencedirect.com/science/article/pii/S2352484721011768](https://www.sciencedirect.com/science/article/pii/S2352484721011768)

## Installation
### From GitHub
1. Clone the repository using either:
   - HTTPS
   ```sh
   git clone https://github.com/tomjanus/myanmar_hydro.git
   ```
   - SSH
   ```sh
   git clone git@github.com:tomjanus/myanmar_hydro.git
   ```
2. Install from source:
   - for development
      ```bash
      pip install -e .
      ```
   - or as a build
      ```bash
      pip install build .
      ```

        or

      ```bash
      python3 -m build --sdist --wheel .
      ```

## Fetching input data
Before the models can be simulated, you will need to download the required model inputs. These are stored in binary `.h5` files and represent time inflow time-series in catchment nodes and rainfall and evaporation time-series at the locations of "large-enough" reservoirs and irrigated areas. The input files are divided into three river basins categories: Irrawaddy, Salween and Sittaung. For each river basin, there are two sets of input data: historical and projected. The projected input data represent 30 different climatic scenarios obtained from global circulation models (GCMs)

To fetch the data, type
```sh
myanmar fetch-inputs
```
in the Console/Terminal. The data with the underlying folder structure should be automatically fetched into `model_inputs` directory from remote (online) resources.

<p align="right">(<a href="#top">back to top</a>)</p>

## Usage
#### Using Command Line Interface (CLI)
In Terminal/Console
```bash
myanmar --help
```
to get information on the usage of the command line interface commands.

<!-- CONTRIBUTING -->
## Contributing

Contributions are what make the open source community such an amazing place to learn, inspire, and create. Any contributions you make are greatly appreciated.

If you have a suggestion that would make this better, please fork the repository and create a pull request. You can also simply open an issue with the tag "*enhancement*".
Don't forget to give the project a star! Thanks again!

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

<p align="right">(<a href="#top">back to top</a>)</p>

## License
[GPL-3.0](https://choosealicense.com/licenses/gpl-3.0/)


<p align="right">(<a href="#top">back to top</a>)</p>

<!-- CONTACT -->
## :mailbox_with_mail: Contact
- Tomasz Janus - tomasz.janus@manchester.ac.uk

Project Link: [https://github.com/tomjanus/myanmar_hydro](https://github.com/tomjanus/myanmar_hydro)

<p align="right">(<a href="#top">back to top</a>)</p>

<!-- ACKNOWLEDGMENTS -->
## Acknowledgments

### Institutions
Development of this software and models was funded the [FutureDams](https://www.futuredams.org/) project and involved many institutions and people **ADD INSTITUTIONS HERE AND PEOPLE INTO CONTRIBUTORS** the [University of Manchester](https://www.manchester.ac.uk/).
<table style="border: 0px hidden white;margin-left:auto;margin-right:auto;">
  <tr>
<td align="center"><a href="https://www.futuredams.org/"><img src="https://github.com/tomjanus/reemission/blob/master/graphics/futuredams-small.png?raw=true" height="90px;" alt=""/></td>
<td align="center"><a href="https://www.manchester.ac.uk/"><img src="https://github.com/tomjanus/reemission/blob/master/graphics/TAB_col_white_background.png?raw=true" height="100px;" alt=""/></td>
  </tr>
</table>

<p align="right">(<a href="#top">back to top</a>)</p>

### Resources
* [Best README Template](https://github.com/othneildrew/Best-README-Template)
* [Choose an Open Source License](https://choosealicense.com)
* [Img Shields](https://shields.io)
* [GitHub Pages](https://pages.github.com)
* [Cookiecutter template for a Python library](https://github.com/ionelmc/cookiecutter-pylibrary)
* [Cookiecutter template for a Python package](https://github.com/audreyfeldroy/cookiecutter-pypackage)

<p align="right">(<a href="#top">back to top</a>)</p>

<!-- ACKNOWLEDGMENTS -->
## References

<p align="right">(<a href="#top">back to top</a>)</p>

## Contributors ✨

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tr>
    <td align="center"><a href="https://github.com/tomjanus"><img src="https://avatars.githubusercontent.com/tomjanus" width="100px;" alt=""/><br /><sub><b>Tomasz Janus</b></sub></a><br /><a href="https://github.com/tomjanus/myanmar_hydro/commits?author=tomjanus" title="Code">💻</a><a href="https://github.com/tomjanus/myanmar_hydro/commits?author=tomjanus" title="Tests">⚠️</a> <a href="https://github.com/tomjanus/myanmar_hydro/issues/created_by/tomjanus" title="Bug reports">🐛</a><a href="#design-TJanus" title="Design">🎨</a><a href="" title="Documentation">📖</a></td>
    <td align="center"><a href="https://github.com/ShellyWin"><img src="https://avatars.githubusercontent.com/ShellyWin" width="100px;" alt=""/><br /><sub><b>Shelly Win</b></sub></a><br /><a href="https://github.com/tomjanus/myanmar_hydro/commits?author=tomjanus" title="Code">💻</a><a href="https://github.com/tomjanus/myanmar_hydro/commits?author=ShellyWin" title="Tests">⚠️</a> <a href="https://github.com/tomjanus/myanmar_hydro/issues/created_by/ShellyWin" title="Bug reports">🐛</a><a href="" title="Design">🎨</a><a href="" title="Documentation">📖</a></td>
    <td align="center"><a href="https://github.com/jojo0094"><img src="https://avatars.githubusercontent.com/jojo0094" width="100px;" alt=""/><br /><sub><b>Aung Kyaw Kyaw</b></sub></a><br /><a href="https://github.com/tomjanus/myanmar_hydro/commits?author=jojo0094" title="Code">💻</a><a href="https://github.com/tomjanus/myanmar_hydro/commits?author=jojo0094" title="Tests">⚠️</a></td>
  </tr>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->
<!-- ALL-CONTRIBUTORS-LIST:END -->

This project follows the [all-contributors](https://github.com/all-contributors/all-contributors) specification. Contributions of any kind welcome!
