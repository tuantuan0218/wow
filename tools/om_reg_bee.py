# -*- coding: utf-8 -*-
"""om-ai 补号蜂：复用 kling-farm 架构，批量注册 platform.om-ai.com 账号并收割 API key。
用法: python om_reg_bee.py <起始序号> <数量>   产出: om_accounts/reg_<序号>_result.json
流程: emailnator/emailmux 别名 → 注册页验证码注册 → 登录 Console → 创建 API key → 落盘
"""
import sys, os, json, time, asyncio, random, string
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from pathlib import Path

FARM = Path(r"D:\tdsh\kling-farm")
OUT_DIR = Path(r"D:\tdsh\wow\om_accounts")
OUT_DIR.mkdir(exist_ok=True)
sys.path.insert(0, str(FARM / "w1" / "scripts"))
from mail_provider import Emailnator, EmailMux, extract_code  # noqa: E402

START = int(sys.argv[1]) if len(sys.argv) > 1 else 1
COUNT = int(sys.argv[2]) if len(sys.argv) > 2 else 5
CONSOLE = "https://account.om-ai.com/user-new/#/loginOm?developer"
PLATFORM = "https://platform.om-ai.com/#/accessToken"


def load_blacklist() -> set:
    bl = set()
    for f in OUT_DIR.glob("reg_*_result.json"):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
            em = j.get("email") or ""
            if em and j.get("registered"):
                bl.add(em.strip().lower())
            for t in j.get("tries", []):
                if t.get("result") == "in-use":
                    bl.add(em.strip().lower())
                    break
        except Exception:
            continue
    return bl


def new_alias(be_nat, be_mux, bl):
    """与 kling_reg_mux 同降级链: googlemail → domain → outlook
    be_nat/be_mux 是单元素 holder list（避免重初始化）"""
    plans = [
        ("emailnator", be_nat, "googlemail", 45),
        ("emailnator", be_nat, "domain", 30),
        ("emailmux", be_mux, "outlook", 20),
    ]
    for backend_name, holder, kind, sleep_s in plans:
        for _ in range(6):
            try:
                if holder[0] is None:
                    holder[0] = Emailnator() if "emailnator" in backend_name else EmailMux()
                cand, st = holder[0].create(kind)
                if "+" in cand or cand.strip().lower() in bl:
                    continue
                return cand, st, holder[0], backend_name
            except Exception as e:
                print(f"[om] {backend_name} err {str(e)[:60]}", flush=True)
            time.sleep(sleep_s)
    return None, None, None, None


async def create_api_key(pg) -> str | None:
    """Console → API Keys → Add → Name + 日期(2027-12-31) → Create → 抓 aaas_ token
    手动成功路径实测：对话框里按钮是 'Create'；日期框 placeholder='Select an expiration date '"""
    import re as _re
    try:
        await pg.goto("https://platform.om-ai.com/developer-web/#/accessToken",
                      wait_until="commit", timeout=90000)
        await pg.wait_for_timeout(6000)
        await pg.locator("button:has-text('Add')").first.click(timeout=10000)
        await pg.wait_for_timeout(1500)
        await pg.locator('input[placeholder*="name" i]').first.fill(
            "pool" + str(int(time.time())), timeout=8000)
        # 日期框：点开后是 arco 日历（年面板 → 2027 → Dec → 31）
        await pg.locator('input[placeholder*="xpiration" i]').first.click(timeout=8000)
        await pg.wait_for_timeout(1200)
        # 年面板头显示 2026（可点击）→ 点它进年列表
        try:
            await pg.locator(".arco-picker-header-year, .arco-picker-header").first.click(timeout=3000)
            await pg.wait_for_timeout(800)
        except Exception:
            pass
        try:
            await pg.evaluate("""() => {
              const y = [...document.querySelectorAll('*')].find(e =>
                e.children.length === 0 && e.innerText?.trim() === '2027' && e.offsetParent);
              if (y) y.click();
            }""")
            await pg.wait_for_timeout(800)
            await pg.evaluate("""() => {
              const m = [...document.querySelectorAll('*')].find(e =>
                e.children.length === 0 && e.innerText?.trim() === 'Dec' && e.offsetParent);
              if (m) m.click();
            }""")
            await pg.wait_for_timeout(800)
        except Exception:
            pass
        await pg.evaluate("""() => {
          const c = [...document.querySelectorAll('.arco-picker-date-value')]
            .find(e => e.offsetParent !== null && e.innerText.trim() === '31');
          if (c) c.click();
        }""")
        await pg.wait_for_timeout(800)
        # Create 按钮在对话框内（不是 get_by_role 全局找，避免撞到页面其他 Create）
        await pg.locator("button:visible", has_text="Create").last.click(timeout=8000)
        await pg.wait_for_timeout(4000)
        txt = await pg.evaluate("() => document.body.innerText || ''")
        m = _re.search(r"aaas_[A-Za-z0-9]{40,}", txt)
        return m.group(0) if m else None
    except Exception as e:
        print(f"[key] create err {str(e)[:80]}", flush=True)
        return None


async def register_one(bee: str) -> dict:
    res = {"bee": bee, "at": time.strftime("%H:%M:%S"), "registered": False, "tries": []}
    be_nat = [None]; be_mux = [None]
    bl = load_blacklist()
    email, mstate, backend_obj, backend = new_alias(be_nat, be_mux, bl)
    if not email:
        res["error"] = "no-fresh-alias"
        return res
    pw = "Oa#" + "".join(random.choices(string.ascii_letters + string.digits, k=14))
    res["email"], res["pass"], res["backend"] = email, pw, backend
    print(f"[om-{bee}] 别名 {email} via {backend}", flush=True)

    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, channel="msedge", timeout=30000,
                                          args=["--disable-blink-features=AutomationControlled"])
        try:
            ctx = await browser.new_context(locale="en-US", viewport={"width": 1360, "height": 860})
            await ctx.add_init_script('Object.defineProperty(navigator,"webdriver",{get:()=>false,configurable:true});')
            pg = await ctx.new_page()
            await pg.goto(CONSOLE, wait_until="commit", timeout=90000)
            await pg.wait_for_timeout(6000)
            # 1. 进注册页
            try:
                await pg.locator("text=/create an account/i").first.click(timeout=10000)
            except Exception:
                pass
            await pg.wait_for_timeout(2000)
            # 2. 填 username/password/email
            await pg.locator('input[placeholder*="sername"], input[type="text"]').first.fill(
                "om" + "".join(random.choices(string.ascii_lowercase, k=8)), timeout=8000)
            pws = pg.locator('input[type="password"]')
            await pws.first.fill(pw, timeout=8000)
            await pg.locator('input[placeholder*="mail"]').first.fill(email, timeout=8000)
            # 3. 发验证码
            await pg.locator("text=/send code/i").first.click(timeout=8000)
            await pg.wait_for_timeout(3000)
            # 4. 收码
            code = None
            deadline = time.time() + 200
            while time.time() < deadline and not code:
                await asyncio.sleep(6)
                try:
                    msgs = backend_obj.inbox(mstate)
                    cands = [m for m in msgs if "om" in (m.get("from", "") + m.get("subject", "")).lower()
                             or "verif" in (m.get("subject", "") + m.get("from", "")).lower()]
                    cands.sort(key=lambda m: m.get("id", ""), reverse=True)
                    if cands:
                        body = backend_obj.message(mstate, cands[0]["id"])
                        code = extract_code(body)
                except Exception as e:
                    print(f"[om-{bee} mail] {str(e)[:50]}", flush=True)
            if not code:
                res["error"] = "no-code"
                print(f"[om-{bee}] 没收到码", flush=True)
                return res
            print(f"[om-{bee}] 码 {code}", flush=True)
            # 5. 填码提交（协议勾选是 arco-checkbox 自定义组件且可能不可见，点 label 而非 input）
            try:
                await pg.locator('label.privacy-policy-checkbox').first.click(timeout=5000)
            except Exception:
                try:
                    await pg.locator('text=/i have read and agree/i').first.click(timeout=5000)
                except Exception as e:
                    print(f"[om-{bee}] 协议勾选失败: {str(e)[:60]}", flush=True)
            await pg.locator('input[placeholder*="erification"], input[placeholder*="ode"]').first.fill(code, timeout=8000)
            await pg.wait_for_timeout(500)
            await pg.get_by_role("button", name="create account").first.click(timeout=8000)
            await pg.wait_for_timeout(10000)
            # 6. 注册成功判定：出现企业/个人选择页 或 Console（先检查错误提示）
            body_txt = await pg.evaluate("() => document.body.innerText || ''")
            if "error" in body_txt.lower() or "失败" in body_txt:
                res["error"] = "form-error: " + body_txt[:200].replace("\n", " ")
                print(f"[om-{bee}] 表单错误: {res['error'][:150]}", flush=True)
                return res
            ok = ("Personal" in body_txt or "Enterprise" in body_txt
                  or "console" in body_txt.lower() or "token" in body_txt.lower())
            if ok and "Personal" in body_txt:
                try:
                    await pg.locator("text=/personal/i").first.click(timeout=8000)
                    await pg.wait_for_timeout(8000)
                    body_txt = await pg.evaluate("() => document.body.innerText || ''")
                except Exception:
                    pass
            res["registered"] = ok
            # 截图留证
            try:
                await pg.screenshot(path=str(OUT_DIR / f"reg_{bee}_after.png"))
            except Exception:
                pass
            # 8. 注册成功 → 创建 API key 并入池
            if ok:
                key = await create_api_key(pg)
                res["api_key"] = key
                if key:
                    with open(r"D:/tdsh/wow/.longtask/_vlx_keys.txt", "a", encoding="utf-8") as f:
                        f.write(key + "\n")
                    print(f"[om-{bee}] KEY 入池 ✓", flush=True)
                else:
                    print(f"[om-{bee}] 注册成功但 key 创建失败（可手动补）", flush=True)
            # 7. 抓 localStorage/cookie 里的 key（om-ai 的 token 可能直接在本地）
            ls = await pg.evaluate("() => JSON.stringify(localStorage)")
            try:
                lsj = json.loads(ls)
                for k, v in lsj.items():
                    if "key" in k.lower() or "token" in k.lower() or "aaas_" in str(v):
                        res.setdefault("local_storage", {})[k] = v[:500]
            except Exception:
                pass
            cookies = await ctx.cookies()
            res["cookies"] = {c["name"]: c["value"][:300] for c in cookies
                              if "om-ai" in c.get("domain", "")}
            print(f"[om-{bee}] 注册{'成功' if ok else '失败'}: keys={list(res.get('local_storage', {}).keys())}", flush=True)
        finally:
            try:
                await browser.close()
            except Exception:
                pass
            json.dump(res, open(OUT_DIR / f"reg_{bee}_result.json", "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
    return res


async def main():
    for n in range(START, START + COUNT):
        bee = str(n)
        for attempt in range(1, 4):
            print(f"=== om reg {bee} attempt {attempt} ===", flush=True)
            r = await register_one(bee)
            if r.get("registered"):
                break
            time.sleep(120)
        time.sleep(60)
    print("DONE", flush=True)

asyncio.run(main())
