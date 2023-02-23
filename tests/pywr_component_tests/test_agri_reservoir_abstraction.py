""" """
import pathlib
from pywr.model import Model
from pywr.notebook import draw_graph
from myanmar_hydro.custom_pywr_code.parameters import OgeeSpillwayParameter


def test_agri_reservoir_abstraction_model(save: bool = False):
    """ """
    OgeeSpillwayParameter.register()
    model = Model.load(
        pathlib.Path('models/agri_reservoir_abstraction_test.json').as_posix())
    model.run()
    if save:
        output_df = model.to_dataframe()
        #output_df.to_hdf(pathlib.Path(
        #    "outputs/reservoir_abstraction_test_outputs.h5"), key="timestep")
        output_df.to_csv(pathlib.Path(
            "outputs/agri_reservoir_abstraction_test.csv"))


if __name__ == "__main__":
    print('Running test model with agricultural reservoir abstraction with outflow via a weir')
    test_agri_reservoir_abstraction_model(save=True)
    print('Model run finished')
