"""Small offline checks. Run from the repo root with python multirate/checks.py."""
import unittest
import numpy as np
from evaluate import check_mix, validate_keys, MODES, ROUNDS
import torch

from model import ByteModel, make_model
from train import MODELS, SEEDS

torch.set_num_threads(1)


class ModelTests(unittest.TestCase):
    def test_future_input_cannot_change_earlier_predictions(self):
        torch.manual_seed(9)
        with torch.no_grad():
            x = torch.randint(256, (3, 35))
            for name in MODELS:
                m = make_model(name)
                original = m(x)
                for split in (1, 7, 8, 9, 16, 22, 33):
                    y = x.clone()
                    y[:, split:] = (y[:, split:] + 79) % 256
                    torch.testing.assert_close(original[:, :split], m(y)[:, :split], atol=0, rtol=0)

    def test_update_count_and_inputs(self):
        x = torch.arange(64)[None, :]
        for stride in (1, 8):
            m = ByteModel(stride)
            seen = []
            m.slow.register_forward_pre_hook(lambda _, args: seen.append(args[0]))
            m(x)
            self.assertEqual(seen[0].shape, (1, 64//stride, 128))
            for i, t in enumerate(range(0,64,stride)):
                ids = [256] * max(0,7-t) + list(range(max(0,t-7),t+1))
                torch.testing.assert_close(seen[0][0,i],m.embed(torch.tensor(ids)).flatten())

    def test_same_initial_weights(self):
        torch.manual_seed(17)
        a = ByteModel(1)
        torch.manual_seed(17)
        b = ByteModel(8)
        for (k,x), (name,y) in zip(a.state_dict().items(), b.state_dict().items(), strict=True):
            self.assertEqual(k,name)
            torch.testing.assert_close(x, y, atol=0, rtol=0)

    def test_complete_score_keys(self):
        rows = [dict(seed=str(seed), mode=name) for seed in SEEDS for name in MODES]
        timings = rows * ROUNDS
        validate_keys(rows, timings)
        with self.assertRaises(ValueError):
            validate_keys(rows[:-1]+[rows[0]], timings)

    def test_mixture(self):
        a, b = np.array([.1, .2]), np.array([.3, .4])
        check_mix((a+b)/2, a, b, .5)
        with self.assertRaises(AssertionError):
            check_mix(a, a, b, .5)
        with self.assertRaises(ValueError):
            check_mix(a, a, b, 1.1)

    def test_matrix_cost(self):
        def cost(m):
            macs = lambda block: sum(p.numel() for p in block.parameters() if p.ndim == 2)
            return macs(m.fast) + macs(m.head) + (
                (macs(m.slow) + macs(m.project))/m.stride if hasattr(m, "slow") else 0)
        self.assertEqual(cost(make_model("wide")), 64995)
        self.assertEqual(cost(make_model("stride8")), 65152)

    def test_training_controls(self):
        m=ByteModel(0)
        x=torch.randint(256,(2,16))
        old=m(x)
        with torch.no_grad():
            m.fast.weight_ih_l0[:,16:].fill_(1e5)
        torch.testing.assert_close(m(x),old,rtol=0,atol=0)


if __name__ == "__main__":
    unittest.main()
