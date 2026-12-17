import re
# Additional recurring template and runtime lines observed in public history
form=re.compile(r"""(?ix)^(?:
contact\s+details|additional\s+context|describe\s+(?:the\s+(?:bug|problem|solution\s+you.d\s+like|idea\s+you.d\s+like|feature)|your\s+environment|alternatives\s+you.ve\s+considered)|
to\s+reproduce|expected\s+behaviou?r|steps\s+to\s+reproduce\s+the\s+behaviou?r|desktop\s*\(please\s+complete.*|smartphone\s*\(please\s+complete.*|
is\s+your\s+feature\s+request\s+related\s+to\s+a\s+problem.*|what\s+should\s+this\s+feature\s+add|where\s+are\s+you\s+running\s+fooocus|
alternatives|screenshots|ad+itional\s+content|your\s+question|full\s+console\s+log|read\s+troubleshoot|if\s+applicable,\s+add\s+screenshots.*|
a\s+clear\s+and\s+concise.*|(?:os|browser|version|device|gpu|vram|cpu|ram|commit\s+(?:revision|hash)|commit|python\s+version)\s*:.*|commit\s+revision\s+.*|
.*\[.*\.log\]\(.*|!!!\s*exception\s+during\s+processing.*|got\s+prompt|[0-9]+\.\s*(?:go\s+to|press|click).*\.{3,}|\d+\s*\.\s*\.{2,}|
loading\s+\d+\s+new\s+models?|update\s+succeeded|already\s+up-to-date|refiner\s+unloaded|using\s+pytorch\s+.*|model_type\s+.*|
(?:lora\s+key\s+not\s+loaded|requested\s+to\s+load|return\s+\w+.*\(|setting\s+up\s+.*query\s+dim|working\s+with\s+z\s+of\s+shape|making\s+attention\s+of\s+type|set\s+vram\s+state|output_data,|running\s+on\s+local\s+url|to\s+create\s+a\s+public\s+link|vae\s+dtype|\[(?:fooocus|parameters|sampler)\]).*
)$""")
def boilerplate(line):
 return form.fullmatch(line.strip('*# >-:.?!'))

