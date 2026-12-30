import hashlib, math, json
from .local_model import complete
def get(fields,i):
    return fields[i] if len(fields)>i else ""
def run(payload):
    message=payload.get("message","")
    if not isinstance(message,str) or len(message)>30000: raise ValueError("Bounded message required")
    segments=[line.split("|") for line in message.splitlines() if line.strip()]
    pid_segments=[s for s in segments if s[0]=="PID"]
    if len(pid_segments)!=1: raise ValueError("Exactly one PID required")
    pid=get(pid_segments[0],3).split("^")[0]
    if not pid.startswith("SIM-"): raise ValueError("Synthetic ID must start SIM-")
    bundle=[{"resource":{"resourceType":"Patient","id":pid}}]
    rows=[]; rejects=[]; lineage=[]
    for index,s in enumerate(segments):
        if s[0]!="OBX": continue
        typ,code,raw,unit,status=get(s,2),get(s,3).split("^")[0],get(s,5),get(s,6),get(s,11)
        if not code or typ not in ("NM","ST") or not raw:
            rejects.append({"segment":index,"reason":"unsupported or incomplete OBX"});continue
        obs={"resourceType":"Observation","id":f"{pid}-obx-{index}","status":"final" if status=="F" else "unknown","subject":{"reference":f"Patient/{pid}"},"code":{"coding":[{"system":"urn:synthetic:local","code":code}]}}
        number=None
        if typ=="NM":
            try: number=float(raw)
            except ValueError: number=None
            if number is None or not math.isfinite(number):
                rejects.append({"segment":index,"reason":"invalid numeric value"});continue
            obs["valueQuantity"]={"value":number,"unit":unit}
        else: obs["valueString"]=raw
        bundle.append({"resource":obs})
        # Staging only; unresolved OMOP standard concept IDs not asserted.
        rows.append({"person_source_value":pid,"measurement_source_value":code,"measurement_concept_id":0,"unit_source_value":unit,"value_as_number":number,"value_source_value":raw})
        lineage.append({"segment":index,"resource_id":obs["id"],"source_code":code})
    result={"synthetic":True,"source_sha256":hashlib.sha256(message.encode()).hexdigest(),"fhir_shaped":{"resourceType":"Bundle","type":"collection","entry":bundle},"omop_staging":rows,"lineage":lineage,"rejected":rejects,"qualification":"Partial mapping, not standards-conformant ETL"}

    if payload.get("use_local_model") is True:
        result["unverified_mapping_draft"]=complete("Given these fictional source codes, describe possible validation questions. Do not invent standard concept IDs or alter the mapping. "+json.dumps([r["measurement_source_value"] for r in rows]))
    return result
