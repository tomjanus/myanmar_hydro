""" """
import pathlib
from pywr.model import Model
from pywr.notebook import draw_graph


def test_agri_reservoir_abstraction_model_control_curve(save: bool = False):
    """ """
    model = Model.load(
        pathlib.Path('models/agri_reservoir_abstraction_control_curve_test.json').as_posix())
    model.run()
    if save:
        output_df = model.to_dataframe()
        #output_df.to_hdf(pathlib.Path(
        #    "outputs/reservoir_abstraction_test_outputs.h5"), key="timestep")
        output_df.to_csv(pathlib.Path(
            "outputs/agri_reservoir_abstraction_test_control_curve.csv"))


if __name__ == "__main__":
    print('Running test model with agricultural reservoir abstraction with reservoir release as a function of volume')
    test_agri_reservoir_abstraction_model_control_curve(save=True)
    print('Model run finished')
