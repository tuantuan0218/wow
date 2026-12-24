echo "=== keystroke ? TCC ?(ssh ????). ? CGEventPost ????: ? zcode.cua-helper ???????,??? python Quartz ==="
python3 -c "
import Quartz, time
def k(code):
    for t in (Quartz.kCGEventKeyDown, Quartz.kCGEventKeyUp):
        e = Quartz.CGEventCreateKeyboardEvent(None, code, t == Quartz.kCGEventKeyDown)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, e)
        time.sleep(0.05)
seq = [40, 37, 47]  # k=28? l=37? ;=47? ??? mac ??
" 2>&1 | head -3
echo "=== ???? python Quartz ??? ==="
python3 -c "import Quartz; print(\"QUARTZ_OK\")" 2>&1
