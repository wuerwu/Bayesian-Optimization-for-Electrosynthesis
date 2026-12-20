from openbox import Optimizer, space as sp

space = sp.Space()
CatL = sp.Real("CatL", 0.0, 1.0, default_value=0)
SubC = sp.Real("SubC", 0.01, 0.05, default_value=0.026)
SolR = sp.Real("SolR", 4, 14, default_value=9)
T = sp.Real("T", 4, 10, default_value=6)
E = sp.Real("E", 1.8, 2.4, default_value=2.16)
space.add_variables([CatL, SubC, SolR, T, E])


def custom(config: sp.Configuration):
    CatL, SubC, SolR, T, E = config['CatL'], config['SubC'], \
        config['SolR'], config['T'], config['E']
    print(config['CatL'], config['SubC'],
          config['SolR'], config['T'], config['E'])

    y1 = T
    y2 = input("yield=")

    result = dict()
    result['objectives'] = [y1, y2]
    return result


if __name__ == "__main__":
    ref_point = [10, 0]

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
    )
    history = opt.run()

    print(history)
    print(history.get_importance())

    history.visualize_html(open_html=True, show_importance=True, verify_surrogate=True, optimizer=opt)
