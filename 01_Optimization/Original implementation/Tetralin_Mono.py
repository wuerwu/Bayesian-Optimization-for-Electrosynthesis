from openbox import Optimizer, space as sp

space = sp.Space()
CatL = sp.Real("CatL", 0.0, 1.0, default_value=0)
SubC = sp.Real("SubC", 0.01, 0.05, default_value=0.038)
SolR = sp.Real("SolR", 4, 14, default_value=5.6)
Cation = sp.Categorical("Cation", ["Li", "Bu4N"], default_value="Li")
Anion = sp.Categorical("Anion", ["ClO4", "BF4"], default_value="ClO4")
T = sp.Real("T", 4, 10, default_value=5.1)
E = sp.Real("E", 1.8, 2.4, default_value=1.91)
space.add_variables([CatL, SubC, SolR, Cation, Anion, T, E])

def custom(config):
    CatL, SubC, SolR, Cation, Anion, T, E = config['CatL'], config['SubC'], config['SolR'], config['Cation'], config['Anion'], config['T'], config['E']
    print(config['CatL'], config['SubC'], config['SolR'], config['Cation'], config['Anion'], config['T'], config['E'])
    y = input("yield=")
    return {'objectives': [y]}

if __name__ == "__main__":
    opt = Optimizer(
        custom,
        space,
        max_runs=30,
        surrogate_type='prf',
        task_id='so',
        logging_dir='logs',
        visualization='advanced',
        auto_open_html=True,
    )
    history = opt.run()

    print(history)
    print(history.get_importance())
