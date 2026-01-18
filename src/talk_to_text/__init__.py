import torch

# Enable TF32 for potential performance gains on compatible hardware
# and to address reproducibility warnings from Pyannote.
if torch.cuda.is_available():
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
