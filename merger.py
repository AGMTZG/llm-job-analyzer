# merger.py
import json
import re

def normalize_title(title: str) -> str:
    """Normaliza títulos para detectar duplicados cross-fuente."""
    if not title:
        return ""
    return re.sub(r'\s+', ' ', title.lower().strip())

def deduplicate(jobs: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for job in jobs:
        key = (
            normalize_title(job.get("titulo", "")),
            (job.get("empresa") or "").lower().strip()
        )
        if key not in seen and key != ("", ""):
            seen.add(key)
            unique.append(job)
    return unique

def merge_sources(
    computrabajo_file: str = "output/jobs.json",
    indeed_file:       str = "output/jobs_indeed.json",
    linkedin_file:     str = "output/jobs_linkedin.json",
    output_file:       str = "output/jobs_merged.json",
) -> dict:
    sources = {
        "computrabajo": computrabajo_file,
        "indeed":       indeed_file,
        "linkedin":     linkedin_file,
    }

    merged = {}

    for source, path in sources.items():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for keyword, jobs in data.items():
                if keyword not in merged:
                    merged[keyword] = []
                for job in jobs:
                    job["fuente"] = job.get("fuente") or source
                    merged[keyword].append(job)
            print(f"{source}: cargado")
        except FileNotFoundError:
            print(f"{source}: archivo no encontrado ({path}), saltando")

    # Deduplicar por keyword
    stats = {}
    for keyword in merged:
        before = len(merged[keyword])
        merged[keyword] = deduplicate(merged[keyword])
        after = len(merged[keyword])
        stats[keyword] = {"antes": before, "despues": after, "duplicados": before - after}

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    total = sum(len(v) for v in merged.values())
    print(f"\nMerge completo → {output_file}")
    for kw, s in stats.items():
        print(f"  {kw}: {s['antes']} → {s['despues']} ({s['duplicados']} duplicados eliminados)")
    print(f"  Total: {total} ofertas únicas")

    return merged

if __name__ == "__main__":
    merge_sources()
