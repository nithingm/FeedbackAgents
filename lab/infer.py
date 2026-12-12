"""Record local model proposals. Scoring is a separate step, outside the prompt."""
import json
import time
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

ROOT = Path(__file__).resolve().parents[1]
MODEL = "google/flan-t5-small"
REVISION = "0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab"
RULES = {
    "create_ticket": "Create a ticket if impact is high or blocker, or the score is 6 or less. Should we create a ticket?",
    "email_summary": "Email only when the customer consents, an address is available and the preference is email followup or callback. Should we email?",
}

def predict(tokenizer, model, case, rule):
    c = case["coverage"]
    text = (f"{case['message']} Impact: {c['impact_level']}. Score: {c['nps_score']}/10. "
            f"Preference: {c['resolution_pref'].replace('_',' ')}. Consent: {'yes' if c['consent_contact'] else 'no'}. "
            f"Address available: {'yes' if c['contact_email'] else 'no'}. {rule} Answer yes or no.")
    start = time.perf_counter()
    tokens = tokenizer(text,return_tensors="pt")
    with torch.inference_mode():
        result = model.generate(**tokens,max_new_tokens=5,do_sample=False,num_beams=1)
    raw = tokenizer.decode(result[0],skip_special_tokens=True).strip()
    return dict(raw=raw,input_tokens=tokens.input_ids.shape[-1],output_tokens=len(result[0])-1,
                ms=round(1000*(time.perf_counter()-start),2))

if __name__ == "__main__":
    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(MODEL,revision=REVISION)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL,revision=REVISION,use_safetensors=True).eval()
    cases = json.loads((ROOT / "docs/lab/cases.json").read_bytes())
    rows = [{"id":c["id"], **{k:predict(tokenizer, model,c,v) for k,v in RULES.items()}} for c in cases]
    (ROOT / "docs/lab/proposals.json").write_text(json.dumps(dict(model=MODEL,revision=REVISION,rows=rows),
        indent=2)+"\n",encoding="utf8",newline="\n")
    print(f"Recorded {len(rows)} local predictions per tool.")
