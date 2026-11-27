import json
from batch_runner import import_pipe_results, mark_done

with open('_result.txt', encoding='utf-8') as f:
    pipe_text = f.read()

batch = json.load(open('_mini_batch.json', encoding='utf-8'))
segments = pipe_text.split('===URL')[1:] if '===URL' in pipe_text else [pipe_text]
for i, seg in enumerate(segments):
    if i < len(batch):
        country = batch[i]['country']
        city = batch[i]['city']
        result = import_pipe_results(seg, country, city)
        print(f'导入 URL{i+1} → {country}/{city}: +{result["added"]} (dup:{result["skipped_dup"]})')

urls = [t['url'] for t in batch]
mark_done(urls)
print(f'✅ 已标记 {len(urls)} 个URL完成')
