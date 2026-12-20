from openbox import Optimizer, space as sp

space = sp.Space()
CatL = sp.Real("CatL", 0.0, 1.0, default_value=0.5)
H2OL = sp.Real("H2OL", 1, 20, default_value=10)
SubC = sp.Real("SubC", 0.01, 0.1, default_value=0.05)
EleL = sp.Real("EleL", 0, 0.2, default_value=0.1)
Anion = sp.Real("Anion", 1, 4, default_value=1)
T = sp.Real("T", 4, 10, default_value=6)
E = sp.Real("E", 0.6, 1.2, default_value=1.0)
space.add_variables([CatL, H2OL, SubC, EleL, Anion, T, E])


def custom(config):
    CatL, H2OL, SubC, EleL, Anion, T, E = config['CatL'], config['H2OL'], config['SubC'], config['EleL'], config['Anion'], config['T'], config['E']
    print(config['CatL'], config['H2OL'], config['SubC'], config['EleL'], config['Anion'], config['T'], config['E'])

    y1 = input("yield=")
    y2 = input("efficiency=")

    result = dict()
    result['objectives'] = [y1, y2]
    return result


if __name__ == "__main__":
    ref_point = [5, 5]

    opt = Optimizer(
        custom,
        space,
        num_objectives=2,
        num_constraints=0,
        max_runs=30,
        surrogate_type='prf',
        acq_type='ehvi',
        acq_optimizer_type='local_random',
        initial_runs=12,
        init_strategy='sobol',
        ref_point=ref_point,
        task_id='mo',
        random_state=1,
        visualization='advanced',
        auto_open_html=True,
    )
    history = opt.run()

    print(history)
    print(history.get_importance())
