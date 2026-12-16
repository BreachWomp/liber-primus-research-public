import sys
from word_orbit_supervisor import run_job

if __name__ == '__main__':
    stage = sys.argv[1]
    if stage not in ('E087', 'E088'):
        raise ValueError('Expected E087 or E088')
    run_job(stage+'-word-orbits', ['experiments/word_orbit.py', stage])
