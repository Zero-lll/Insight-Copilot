"""End-to-end local project acceptance. Disposable browser contexts, no model calls."""
import sys,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from preview_v3 import serve
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
fixture=sys.argv[1]=='--fixture'
srv=serve(0,fixture=True) if fixture else serve(0,Path(sys.argv[1]))
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as w:
 import os
 b=w.chromium.launch(channel=os.getenv('IC_BROWSER','chrome') or None)
 for width in [1440,1280,390]:
    p=b.new_page(viewport=dict(width=width,height=940),reduced_motion='reduce')
    p.set_default_timeout(5000)
    errors=[]
    p.on('pageerror',lambda e:(errors.append(str(e)),print(e,flush=True)))
    p.goto(f'http://127.0.0.1:{srv.server_port}/?forest&test=1')
    d=p.locator('.project40')
    def snap(name):
        p.screenshot(path=out/f'{name}-{width}.png')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert d.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
    def button(name):return d.get_by_role('button',name=name,exact=True).first
    def label(name):return d.get_by_label(name,exact=True)
    if not fixture:
        p.locator('.source43').filter(has_text='25,238').wait_for()
        assert '合成演练' not in p.inner_text('body')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.screenshot(path=out/f'home-{width}.png')
    if fixture:
        p.locator('.forecast').filter(has_text='可检索').wait_for()
        assert '25,238' not in p.inner_text('body') and '19 条精选摘要' not in p.inner_text('body')
        p.screenshot(path=out/f'home-{width}.png')
    p.click('#projects40')
    label('项目名称').fill('工作流复用研究')
    label('希望做出的产品决策').fill('是否应优先改进创作工作流的保存和恢复体验？')
    button('创建项目').click()
    if fixture:
        assert all(label(name).is_checked() for name in ['InvokeAI','ComfyUI'])
        assert label('起始日期').input_value()=='2025-01-01' and label('结束日期').input_value()=='2025-12-31'
    for name in ['InvokeAI','ComfyUI']:label(name).check()
    label('起始日期').fill('2025-01-01')
    label('结束日期').fill('2025-12-31')
    snap('methods')
    def execute(key):
        try:
            with p.expect_response(lambda r:r.url.endswith('/api/research'),timeout=18000) as response:
                button('核对范围并开始研究').click()
        except Exception:
            print(d.inner_text()[-500:]);raise
        result=response.value.json()
        print(width,key,result.get('error'),result.get('method40'),flush=True)
        assert result['method40']['id']==key
        p.get_by_text('返回项目',exact=True).wait_for()
        return result
    if fixture:
        label('起始日期').fill('2025-02-01')
        label('结束日期').fill('2025-02-28')
        button('核对范围并开始研究').click()
        d.get_by_text('未收录记录',exact=False).wait_for()
        label('起始日期').fill('2025-01-01')
        label('结束日期').fill('2025-12-31')
        p.route('**/api/preview',lambda route:route.fulfill(status=503,json={'error':'查询失败，请稍后再试'}))
        button('核对范围并开始研究').click()
        d.get_by_text('查询失败',exact=False).wait_for()
        p.unroute('**/api/preview')
    execute('compare')
    if fixture:
        p.screenshot(path=out/f'result-{width}.png')
        p.get_by_text('已核对范围、原帖与结论',exact=True).first.click()
        p.get_by_text('请先打开证据再确认',exact=True).first.wait_for()
        with p.expect_popup() as win:p.locator('.rvRow a').first.click()
        win.value.get_by_text('合成演练 · 非真实反馈').wait_for()
        win.value.close()
        p.get_by_text('请先打开证据再确认',exact=True).first.click()
        p.get_by_text('有帮助',exact=True).first.click()
    p.locator('.rvRow select').first.select_option('支持线索')
    url=p.locator('.rvPins a').first.get_attribute('href')
    if fixture:
        p.get_by_label('标记 InvokeAI #2',exact=True).first.select_option('可能反例')
    else:p.locator('.rvRow select').nth(1).select_option('可能反例')
    p.locator('.rvFields textarea').first.fill('待核查保存后能否跨版本打开')
    p.get_by_text('存入项目',exact=True).click()
    d.locator('.pBody').get_by_text('工作流复用研究',exact=True).click()
    snap('project')
    if width==1440:
        for name,key in [('更新前后','change'),('异常趋势','signal')]:
            button('分析方法').click()
            label('分析方法').select_option(name)
            if key=='change':
                label('分界日').fill('2026-01-01')
                button('核对范围并开始研究').click()
                assert '分界日前后' in d.inner_text()
                label('分界日').fill('2025-07-01')
                button('核对范围并开始研究').click()
                d.get_by_text('已调整为',exact=False).wait_for()
            execute(key)
            p.get_by_text('返回项目',exact=True).click()
    button('机会池').click()
    button('新建机会').click()
    for item in d.locator('fieldset input').all():item.check()
    label('机会标题').fill('工作流保存与恢复')
    label('验证方法与对照').fill('用同一工作流在两个版本中保存、重启并恢复')
    label('观察指标及判断标准').fill('固定版本和插件，记录恢复成功次数 / 总尝试数')
    label('验收条件').fill('同一工作流连续恢复 3 次，节点和参数均一致')
    button('保存并生成 PRD').click()
    assert '可能反例' in d.inner_text() and d.locator('.pDraft a').first.get_attribute('href')==url
    snap('draft')
    with p.expect_download() as dl:button('导出 PRD').click()
    content=Path(dl.value.path()).read_text('utf8')
    if fixture:
        assert '合成演练' in content and '/fixture/' in url
        (out/'draft.md').write_text(content,encoding='utf8')
    if fixture:
        assert '数据库主帖 12 / 筛选记录 12 / 可检索 11 / 初步命中 8 / 有效判读 0' in content
        assert '合成演练' in content and '/fixture/ic-fixture/InvokeAI/issues/2' in content
        assert 'github.com/ic-fixture' not in content
    assert '尚无实际验证记录' in content and url in content
    assert ('3 次研究、4 份快照' if width==1440 else '1 次研究、2 份快照') in content
    if width==1440:
        assert '后减前' in content and ('不足四个连续' if fixture else '可比窗口') in content
        if fixture:assert '后减前 -50.00' in content
    button('编辑机会').click()
    label('当前阶段').select_option('准备验证')
    label('验证优先级').select_option('优先验证')
    label('决策理由').fill('先核实版本影响')
    button('保存并生成 PRD').click()
    p.reload();p.click('#projects40');button('机会池').click()
    label('筛选阶段').select_option('暂缓')
    assert '这个阶段暂无机会' in d.inner_text()
    label('筛选阶段').select_option('准备验证')
    assert '修订 2' in d.inner_text() and '优先验证' in d.inner_text()
    snap('pool')
    button('决策日志').click()
    assert '修订 1' in d.inner_text() and '修订 2' in d.inner_text()
    button('研究记录').click()
    with p.expect_download() as packet:button('导出项目记录').click()
    doc=Path(packet.value.path()).read_text('utf8')
    assert url in doc and '优先验证' in doc and '先核实版本影响' in doc
    if fixture:
        events=p.evaluate("load('localStorage',prefix+'events',[])")
        assert '跨版本打开' not in str(events) and '工作流' not in str(events)
        ids=lambda name:{x['task'] for x in events if x['name']==name}
        for name in ['evidence_opened','quality_accepted','feedback_submitted','decision_saved','draft_exported']:
            assert ids(name)&ids('research_completed'),name
        assert p.evaluate("usageSummary(load('localStorage',prefix+'events',[])).发起")==0
        assert p.evaluate("usageSummary(load('localStorage',prefix+'events',[]).map(x=>({...x,kind:'local'}))).已导出草稿")==len(ids('draft_exported'))
        data=p.evaluate("load('localStorage',prefix+'projects40',{}).projects[0]")
        assert data['reports'][-1]['pins']==[] and len(data['reports'][-2]['pins'])==2
        p.get_by_text('关闭工作区',exact=True).click()
        p.locator('.usage41 summary').click()
        p.get_by_text('清除本机事件',exact=True).click()
        assert p.evaluate("localStorage.getItem(prefix+'events')===null")
        assert p.evaluate("!!localStorage.getItem(prefix+'projects40')")
        p.get_by_text('回看 DeepSeek 实测',exact=True).click()
        p.locator('article').filter(has_text='本次打开未调用模型').wait_for()
        assert '支持 2 条，反例 1 条' in p.inner_text('article')
        assert '未使用模型' not in p.evaluate('markdown(shown)')
    assert not errors
    print(width,'OK',flush=True)
    p.close()
 b.close()
srv.shutdown()
