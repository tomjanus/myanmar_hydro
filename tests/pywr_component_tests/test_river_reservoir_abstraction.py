""" """
import pathlib
from pywr.model import Model
from pywr.notebook import draw_graph


def test_river_reservoir_abstraction_model(save: bool = False):
    """ """
    model = Model.load(
        pathlib.Path('models/river_abstraction_with_storage_test.json').as_posix())
    model.run()
    if save:
        output_df = model.to_dataframe()
        #output_df.to_hdf(pathlib.Path(
        #    "outputs/river_abstraction_test_outputs.h5"), key="timestep")
        output_df.to_csv(pathlib.Path(
            "outputs/river_reservoir_abstraction_test_output.csv"))


if __name__ == "__main__":
    print('Running test model with river and reservoir mixed abstraction')
    test_river_reservoir_abstraction_model(save=True)
    print('Model run finished')
