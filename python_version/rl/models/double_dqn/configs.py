"""Default hyperparameters; explicit constructor arguments override these values."""

CONFIG = {
    "gamma": 0.99,
    "learning_rate": 0.001,
    "batch_size": 64,
    "replay_capacity": 20000,
    "epsilon": 0.8,
    "epsilon_min": 0.05,
    "epsilon_decay": 0.995,
    "target_update_interval": 100
}
