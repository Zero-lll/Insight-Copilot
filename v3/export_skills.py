"""Export existing V2 method contracts as individual portable instructions. No installation."""
from pathlib import Path
import json,sys,shutil

ROOT=Path(__file__).resolve().parents[1]

def export(dest):
    registry=json.loads((ROOT/'outputs/V2/skills/registry.json').read_text('utf-8-sig'))
    dest.mkdir(exist_ok=False)
    for key,item in registry.items():
        name='insight-'+key
        if key not in {'pain','compare','journey','priority','verify','report','visualization'}:
            raise ValueError('unexpected method')
        folder=dest/name
        folder.mkdir()
        desc=item['goal']+'。适用范围为'+item['use']+'。排除'+item['exclude']+'。'
        body=f"""---
name: {name}
description: {json.dumps(desc,ensure_ascii=False)}
metadata:
  version: "{item['version']}"
---

# {item['goal']}

{item['method']}

- 可调整步骤为{item['dynamic']}。
- 异常处理遵循原约定，{item['failure']}。
- 只有已授权的宿主工具可执行查询。缺少工具时报告缺口，不自行联网或编造结果。
- 用「{item['test']}」检查适用性，按[方法契约](contract.json)的输入、工具白名单和结果字段验收。
"""
        (folder/'SKILL.md').write_text(body,'utf8')
        (folder/'contract.json').write_text(json.dumps(item,ensure_ascii=False,indent=2)+'\n','utf8')
    for folder in (ROOT/'v3/skills').iterdir():
        if not folder.is_dir() or not (folder/'SKILL.md').exists():continue
        (dest/folder.name).mkdir()
        for part in ('SKILL.md','contract.json'):
            shutil.copyfile(folder/part,dest/folder.name/part)

if __name__=='__main__':export(Path(sys.argv[1]))
