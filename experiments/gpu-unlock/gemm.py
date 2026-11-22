#!/usr/bin/env python3
"""CUDA-event GEMM throughput and independent CPU float64 accuracy checks."""
import hashlib,json,statistics,time
import torch

torch.set_num_threads(2)
torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction=False
torch.backends.cuda.matmul.allow_bf16_reduced_precision_reduction=False
if hasattr(torch.backends.cuda.matmul,'allow_fp16_accumulation'):
    torch.backends.cuda.matmul.allow_fp16_accumulation=False
assert torch.cuda.device_count()==2
for device in range(2):
    torch.cuda.set_device(device)
    for name,dtype in [('fp16',torch.float16),('bf16',torch.bfloat16),('tf32',torch.float32)]:
        torch.backends.cuda.matmul.allow_tf32=name=='tf32'
        g=torch.Generator().manual_seed(20261028)
        # Quantize first, then use the exact same inputs in the CPU reference.
        a=torch.randn((512,512),generator=g).to(dtype)
        b=torch.randn((512,512),generator=g).to(dtype)
        ref=a.double()@b.double()
        got=(a.cuda()@b.cuda()).cpu().double()
        relative_rms=((got-ref).square().mean()/ref.square().mean()).sqrt().item()
        assert torch.isfinite(got).all() and relative_rms < {'fp16':0.001,'bf16':0.005,'tf32':0.002}[name],relative_rms
        accuracy_hash=hashlib.sha256(got.numpy().tobytes()).hexdigest()
        torch.manual_seed(20261028)
        a=torch.randn((8192,8192),device='cuda',dtype=dtype)
        b=torch.randn((8192,8192),device='cuda',dtype=dtype)
        c=torch.empty_like(a)
        for _ in range(10):torch.mm(a,b,out=c)
        torch.cuda.synchronize()
        samples=[]
        for _ in range(5):
            start=torch.cuda.Event(enable_timing=True);end=torch.cuda.Event(enable_timing=True)
            start.record()
            for _ in range(20):torch.mm(a,b,out=c)
            end.record();end.synchronize()
            samples.append(2*8192**3/(start.elapsed_time(end)/1000/20)/1e12)
        assert torch.isfinite(c).all()
        print(json.dumps({'gpu':device,'name':torch.cuda.get_device_name(device),'dtype':name,
            'torch':torch.__version__,'cuda':torch.version.cuda,'samples_tflops':samples,
            'median_tflops':statistics.median(samples),'relative_rms':relative_rms,
            'accuracy_sha256':accuracy_hash,'at':time.time()}),flush=True)
        del a,b,c
        torch.cuda.empty_cache()
