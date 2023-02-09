""" """
import pathlib
from pywr.model import Model
from pywr.notebook import draw_graph


def test_reservoir_abstraction_model(save: bool = False):
    """ """
    model = Model.load(
        pathlib.Path('models/reservoir_abstraction_test.json').as_posix())
    model.run()
    if save:
        output_df = model.to_dataframe()
        #output_df.to_hdf(pathlib.Path(
        #    "outputs/reservoir_abstraction_test_outputs.h5"), key="timestep")
        output_df.to_csv(pathlib.Path(
            "outputs/reservoir_abstraction_test_test_output.csv"))


if __name__ == "__main__":
    print('Running test model with reservoir abstraction')
    test_reservoir_abstraction_model(save=True)
    print('Model run finished')
