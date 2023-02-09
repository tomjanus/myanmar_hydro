""" """
import pathlib
from pywr.model import Model
from pywr.notebook import draw_graph
from myanmar_hydro.custom_pywr_code.parameters import (
    IrrigationWaterRequirementParameter)
from myanmar_hydro.custom_pywr_code.recorders import (
    RelativeCropYieldRecorder)


def test_irr_model(save: bool = False):
    """ """
    IrrigationWaterRequirementParameter.register()
    RelativeCropYieldRecorder.register()
    model = Model.load(
        pathlib.Path('models/irr_network_test.json').as_posix())
    model.run()
    if save:
        output_df = model.to_dataframe()
        #output_df.to_hdf(pathlib.Path(
        #    "outputs/irrigation_test_outputs.h5"), key="timestep")
        output_df.to_csv(pathlib.Path(
            "outputs/irrigation_test_output.csv"))


if __name__ == "__main__":
    print('Running test model with custom irrigation water demand')
    test_irr_model(save=True)
    print('Model run finished')
