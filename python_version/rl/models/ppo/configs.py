"""Default hyperparameters; explicit constructor arguments override these values."""

CONFIG = {
    "gamma": 0.99,
    "learning_rate": 0.0003,
    "entropy_coefficient": 0.01,
    "value_coefficient": 0.5,
    "clip_ratio": 0.2,
    "update_epochs": 4,
    "minibatch_size": 128
}
