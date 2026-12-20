from openbox import Optimizer, space as sp

space = sp.Space()
CatL = sp.Real("CatL", 0.0, 1.0, default_value=0.0)
SubC = sp.Real("SubC", 0.01, 0.05, default_value=0.026)
SolR = sp.Real("SolR", 4, 14, default_value=9)
AddL = sp.Real("AddL", 0.0, 1.0, default_value=0.0)
Cation = sp.Categorical("Cation", ["Li", "Bu4N"], default_value="Bu4N")
Anion = sp.Categorical("Anion", ["ClO4", "BF4"], default_value="ClO4")
T = sp.Real("T", 4, 10, default_value=6)
E = sp.Real("E", 1.8, 2.4, default_value=2.16)
space.add_variables([CatL, SubC, SolR, AddL, Cation, Anion, T, E])

def custom(config):
    CatL, SubC, SolR, AddL, Cation, Anion, T, E = config['CatL'], config['SubC'], \
        config['SolR'], config['AddL'], config['Cation'], config['Anion'], config['T'], config['E']
    print(config['CatL'], config['SubC'],
          config['SolR'], config['AddL'], config['Cation'], config['Anion'], config['T'], config['E'])
    y = input("Result:")
    return {'objectives': [y]}

if __name__ == "__main__":
    opt = Optimizer(
        custom,
        space,
        max_runs=30,
        surrogate_type='prf',
        task_id='serial-2',
        logging_dir='logs',
    )
    history = opt.run()

    print(history)
    print(history.get_importance())
