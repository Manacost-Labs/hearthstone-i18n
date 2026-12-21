"""Optional local cross-language similarity filter. Keep raw scores private."""
import hashlib

MODEL = "Xenova/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "2c4055b12046f11709e9df2c122e59ffbdc2f900"
FILES = {"model.onnx": "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc",
         "tokenizer.json": "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441"}


def similarities(pairs, model_dir):
    import numpy as np
    import onnxruntime as rt
    from tokenizers import Tokenizer
    for name, digest in FILES.items():
        if hashlib.sha256((model_dir / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected {name} checksum")
    tok = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
    tok.no_truncation()
    tok.no_padding()
    opts = rt.SessionOptions()
    opts.intra_op_num_threads = 5
    session = rt.InferenceSession(str(model_dir / "model.onnx"), opts, providers=["CPUExecutionProvider"])
    texts = sorted({s for pair in pairs for s in pair})
    encoded = sorted(((tok.encode(t).ids, t) for t in texts), key=lambda x: len(x[0]))
    encoded = [(ids, text) for ids, text in encoded if len(ids) <= 256]
    vectors = {}
    for start in range(0, len(encoded), 24):
        batch = encoded[start:start + 24]
        ids = np.full((len(batch), len(batch[-1][0])), 1, dtype=np.int64)
        mask = np.zeros_like(ids)
        for j, (seq, _) in enumerate(batch):
            ids[j, :len(seq)] = seq
            mask[j, :len(seq)] = 1
        hidden = session.run(None, dict(input_ids=ids, attention_mask=mask,
                                        token_type_ids=np.zeros_like(ids)))[0]
        pooled = (hidden * mask[:, :, None]).sum(axis=1)
        for (_, text), vec in zip(batch, pooled):
            vectors[text] = vec / max(1e-9, np.linalg.norm(vec))
    return {pair: round(float(vectors[pair[0]] @ vectors[pair[1]]), 5)
            for pair in pairs if all(t in vectors for t in pair)}
