""" """
import pathlib
from pywr.model import Model


def test_river_abstraction_model(save: bool = False):
    """ """
    model = Model.load(
        pathlib.Path('models/split_node_model.json').as_posix())
    model.run()
    output_df = model.to_dataframe()
    assert output_df.mean(axis=0).values.tolist() == [4,1]
    if save:
        output_df.to_csv(pathlib.Path("outputs/split_node_model.csv"))


if __name__ == "__main__":
    print('Running test model with river split')
    test_river_abstraction_model(save=True)
    print('Model run finished')
