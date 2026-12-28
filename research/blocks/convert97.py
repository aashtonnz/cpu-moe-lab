"""Repack two pinned Qwen2 backbones using the same stock gguf quantizers."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import gguf
import numpy as np

MODELS={
 'block':('Efficient-Large-Model/Fast_dLLM_v2_1.5B','25093b6f63300adfd57f72145083c8a528fe4f16',
          '8d267bb8b935f2e15148ba1175b67dba70261a696ec931dd0a3b0f27f9f3c434',
          'cb2105b66192c5a532e2a098dc899df86eca233b4faa48461211e4312c8b3568'),
 'serial':('Qwen/Qwen2.5-1.5B-Instruct','989aa7980e4cf806f80c7fef2b1adb7bc71aa306',
           'dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee',
           'c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539')}


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def fetch(url):
    return subprocess.check_output(['curl','-fsSL','--retry','2',url])


def convert(d,name,local=None):
    repo,rev,model_hash,tok_hash=MODELS[name]
    url=f'https://huggingface.co/{repo}/resolve/{rev}/'
    d.mkdir(parents=True,exist_ok=True)
    tok=d/(name+'.json')
    tok.write_bytes(fetch(url+'tokenizer.json'))
    assert digest(tok)==tok_hash
    raw=Path(local).read_bytes() if local else fetch(url+'model.safetensors')
    assert hashlib.sha256(raw).hexdigest()==model_hash
    print(name,'verified source',flush=True)
    # Read the fixed BF16 layout only after verifying the exact file.
    start=int.from_bytes(raw[:8],'little')+8
    source=json.loads(raw[8:start])
    output=d/(name+'.gguf')
    w=gguf.GGUFWriter(output,'qwen2')
    w.add_name(name)
    w.add_context_length(32768)
    w.add_embedding_length(1536)
    w.add_block_count(28)
    w.add_head_count(12)
    w.add_head_count_kv(2)
    w.add_layer_norm_rms_eps(1.e-6)
    w.add_rope_freq_base(1.e6)
    w.add_feed_forward_length(8960)
    w.add_tokenizer_model('none')
    w.add_vocab_size(151936)
    w.add_quantization_version(gguf.GGML_QUANT_VERSION)
    names=gguf.get_tensor_name_map(gguf.MODEL_ARCH.QWEN2,28)
    for key,t in source.items():
        if key=='__metadata__':
            continue
        ggname=names.get_name(key,try_suffixes=('.weight','.bias'))
        assert ggname and t['dtype']=='BF16'
        a,b=t['data_offsets']
        data=np.frombuffer(raw,dtype='<u2',offset=start+a,count=(b-a)//2).reshape(t['shape'])
        if data.ndim==1:
            w.add_tensor(ggname,(data.astype(np.uint32)<<16).view(np.float32))
            continue
        qt=gguf.GGMLQuantizationType.Q8_0 if ggname=='token_embd.weight' else gguf.GGMLQuantizationType.Q4_0
        chunks=[]
        for i in range(0,len(data),768):
            x=(data[i:i+768].astype(np.uint32)<<16).view(np.float32)
            chunks.append(gguf.quants.quantize(x,qt))
        w.add_tensor(ggname,np.concatenate(chunks),raw_dtype=qt)
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    print(output,output.stat().st_size,digest(output),flush=True)


if __name__=='__main__':
    convert(Path(sys.argv[1]),*sys.argv[2:])
