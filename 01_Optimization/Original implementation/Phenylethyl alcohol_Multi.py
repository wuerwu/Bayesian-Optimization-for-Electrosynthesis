from openbox import Optimizer, space as sp

space = sp.Space()
CatT = sp.Real("CatT", 1, 5, default_value=1)
CatL = sp.Real("CatL", 0.0, 2.0, default_value=2)
SubC = sp.Real("SubC", 0.01, 0.05, default_value=0.015)
H2OL = sp.Real("H2OL", 1, 20, default_value=10)
T = sp.Real("T", 12, 20, default_value=20)
E = sp.Real("E", 1.2, 1.8, default_value=1.5)
space.add_variables([CatT, CatL, SubC, H2OL, T, E])


def custom(config):
    CatT, CatL, SubC, H2OL, T, E = config['CatT'], config['CatL'], config['SubC'], config['H2OL'], config['T'], config['E']
    print(config['CatT'], config['CatL'], config['SubC'], config['H2OL'], config['T'], config['E'])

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
