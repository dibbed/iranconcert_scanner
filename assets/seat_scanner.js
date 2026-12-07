/****************************************
 * seat_scanner.js
 * منطق اسکن/کلیک صندلی‌ها + سابمیت خودکار
 * پیکربندی از بیرون تزریق می‌شود: const CONFIG = __CONFIG__;
 * 
 * Author: dibbed
 * GitHub: https://github.com/dibbed
 ****************************************/

(function () {
    // ⚠️ کانفیگ از بیرون تزریق می‌شود (پایتون)
    const CONFIG = __CONFIG__;

    const MARK_ATTR = "data-autoClicked";
    // One documented DOM profile. Unknown/ambiguous layouts fail closed.
    const DOM = Object.freeze({
        rows: ".seatRow",
        header: ".seatRowHeader",
        chairs: '[class*="chair"]',
        available: "chairActive"
    });
    if (typeof window.__seatScannerStop === 'function') window.__seatScannerStop();
    let intervalId = null;
    let submitTimer = null;
    let submitted = false;
    let completed = false;
    let clickedGroups = 0;

    // حافظهٔ گروه‌هایی که قبلاً انتخاب شده‌اند (برای جلوگیری از کلیک تکراری بین چرخه‌ها)
    const clickedGroupsMemory = new Set();

    // --- کمک‌ها ---
    const toAsciiDigits = (s) =>
        String(s)
            .replace(/[۰-۹]/g, d => "۰۱۲۳۴۵۶۷۸۹".indexOf(d))
            .replace(/[٠-٩]/g, d => "٠١٢٣٤٥٦٧٨٩".indexOf(d));

    const toInt = (v) => {
        if (v == null) return NaN;
        const m = toAsciiDigits(String(v)).trim().match(/^\d+$/);
        return m ? parseInt(m[0], 10) : NaN;
    };

    function inSeatRange(num) {
        if (isNaN(num)) return false;
        const fromOk = CONFIG.SEAT_FROM == null || num >= CONFIG.SEAT_FROM;
        const toOk = CONFIG.SEAT_TO == null || num <= CONFIG.SEAT_TO;
        return fromOk && toOk;
    }

    function getRowNumber(rowEl) {
        const idMatch = toAsciiDigits(rowEl.id || "").match(/^(?:row)?(\d+)$/i);
        const idNum = idMatch ? toInt(idMatch[1]) : NaN;
        if (!isNaN(idNum)) return idNum;
        const hdr = rowEl.querySelector(DOM.header);
        if (hdr) {
            const n = toInt(hdr.textContent);
            if (!isNaN(n)) return n;
        }
        return null;
    }

    // فقط chairActive و کلیک‌نشده و فعال
    function isAvailable(seat) {
        if (!seat.classList.contains(DOM.available)) return false;
        if (seat.getAttribute(MARK_ATTR) === "1") return false;
        if (seat.hasAttribute("disabled") || seat.getAttribute("aria-disabled") === "true") return false;
        return true;
    }

    function getSeatNumber(seat) {
        // اولویت با attributeهایی مثل n یا data-n
        const nAttr = seat.getAttribute("n") ?? seat.getAttribute("data-n");
        // An explicitly present but invalid attribute must not be rescued
        // by unrelated display text.
        return nAttr !== null ? toInt(nAttr) : toInt(seat.textContent);
    }

    function startsAfterAisle(seat) {
        const comp = getComputedStyle(seat);
        const ml = comp.marginLeft || seat.style.marginLeft || seat.style["Margin-Left"];
        const px = parseFloat(ml);
        return !isNaN(px) && px > CONFIG.AISLE_MARGIN_PX;
    }

    function getRowSeats(rowEl) {
        // فقط عناصر صندلی (هر چی کلاسش شامل "chair" هست) و نه header
        return [...rowEl.querySelectorAll(DOM.chairs)].filter(el => !el.classList.contains("seatRowHeader"));
    }

    // تقسیم ردیف به «سگمنت»‌ها: بخش‌هایی بین راهروها
    function splitIntoSegments(seats) {
        const segs = [];
        let cur = [];
        for (const s of seats) {
            if (startsAfterAisle(s)) {
                if (cur.length) segs.push(cur);
                cur = [];
            }
            cur.push(s);
        }
        if (cur.length) segs.push(cur);
        return segs;
    }

    // پیدا کردن گروه‌های دقیقاً چسبیده و متوالی داخل یک سگمنت
    function findGroupsInSegment(seg, size, rowNumber) {
        const out = [];
        // از روی indexهای پشت‌سرهمِ خودِ سگمنت می‌بریم (strict adjacency)
        let i = 0;
        while (i + size <= seg.length) {
            const windowSeats = seg.slice(i, i + size);

            // همه داخل بازه و قابل خرید باشند
            const nums = windowSeats.map(getSeatNumber);
            const allInRange = nums.every(n => inSeatRange(n));
            const allAvail = windowSeats.every(isAvailable);

            // شماره‌ها دقیقاً متوالی: n, n+1, n+2, ...
            let numbersConsecutive = true;
            for (let k = 1; k < nums.length; k++) {
                if (isNaN(nums[k - 1]) || isNaN(nums[k]) || nums[k] !== nums[k - 1] + 1) {
                    numbersConsecutive = false; break;
                }
            }

            if (allInRange && allAvail && numbersConsecutive) {
                const key = `${rowNumber}:${nums.join(",")}`;
                if (!clickedGroupsMemory.has(key)) {
                    out.push({ group: windowSeats, key, nums });
                    // اگر نخواهیم هم‌پوشانی، از بعدِ این گروه می‌پریم
                    if (CONFIG.AVOID_OVERLAP_IN_SCAN) {
                        i += size;
                        continue;
                    }
                }
            }

            // در حالت عادی یک قدم جلو می‌رویم (برای امکان هم‌پوشانی)
            i += 1;
        }
        return out;
    }

    function findConsecutiveGroupsInRow(rowEl, size, rowNumber) {
        const seats = getRowSeats(rowEl);
        const segments = splitIntoSegments(seats);
        const results = [];
        for (const seg of segments) {
            const found = findGroupsInSegment(seg, size, rowNumber);
            for (const f of found) results.push(f);
        }
        return results;
    }

    function clickGroup(group, rowNum, key, nums) {
        if (group.some(seat => !seat.isConnected || !isAvailable(seat))) return false;
        try {
            for (const seat of group) {
                if (!seat.isConnected || !isAvailable(seat)) {
                    throw new Error("Seat changed during selection");
                }
                seat.setAttribute(MARK_ATTR, "1");
                seat.click();
            }
        } catch (error) {
            completed = true;
            window.__seatScannerStop(true);
            console.warn("Selection interrupted; review manually.", error);
            return false;
        }
        clickedGroupsMemory.add(key);
        console.log(`Selection attempted: row ${rowNum}, seats ${nums.join(", ")}`);
        return true;
    }

    // پیدا کردن و کلیک روی دکمه «ثبت سفارش»
    function findSubmitButton() {
        if (CONFIG.SUBMIT_SELECTOR) {
            const matches = document.querySelectorAll(CONFIG.SUBMIT_SELECTOR);
            return matches.length === 1 ? matches[0] : null;
        }
        const byOnclick = document.querySelectorAll('button[onclick*="IsValidSelectedSeats"]');
        if (byOnclick.length) return byOnclick.length === 1 ? byOnclick[0] : null;
        const byText = [...document.querySelectorAll("button, .btn, [role=button]")]
            .filter(b => (b.textContent || "").trim().includes("ثبت سفارش"));
        return byText.length === 1 ? byText[0] : null;
    }

    function submitAndStop() {
        if (submitted || submitTimer !== null) return;
        window.__seatScannerStop();
        const btn = findSubmitButton();
        if (!btn || btn.disabled || btn.getAttribute("aria-disabled") === "true") {
            console.warn("Submit button unavailable; review manually.");
            return;
        }
        submitTimer = setTimeout(() => {
            submitTimer = null;
            if (submitted || !btn.isConnected || btn.disabled || btn.getAttribute("aria-disabled") === "true") return;
            submitted = true;
            try {
                btn.click();
                console.log("Submit click attempted; verify the result manually.");
            } catch (error) {
                console.warn("Submit attempt uncertain; review manually.", error);
            }
        }, CONFIG.BEFORE_SUBMIT_DELAY_MS);
    }

    function scanOnce() {
        if (submitted || completed) return;

        const rows = [...document.querySelectorAll(DOM.rows)];
        const rowMap = new Map();
        for (const row of rows) {
            const number = getRowNumber(row);
            const seatNumbers = getRowSeats(row).map(getSeatNumber);
            if (!Number.isSafeInteger(number) || number < 1 || rowMap.has(number)
                || seatNumbers.some(n => !Number.isSafeInteger(n) || n < 1)
                || new Set(seatNumbers).size !== seatNumbers.length) {
                completed = true;
                window.__seatScannerStop(true);
                console.warn("Unknown or ambiguous seating layout; review manually.");
                return;
            }
            rowMap.set(number, row);
        }

        const from = Math.max(1, CONFIG.ROW_FROM);
        const to = Math.min(36, CONFIG.ROW_TO);


        for (let r = from; r <= to; r++) {
            const rowEl = rowMap.get(r);
            if (!rowEl) continue;

            const groups = findConsecutiveGroupsInRow(rowEl, CONFIG.GROUP_SIZE, r);
            for (const { group, key, nums } of groups) {
                if (!clickGroup(group, r, key, nums)) {
                    if (completed) return;
                    continue;
                }
                clickedGroups++;
                if (clickedGroups >= CONFIG.GROUPS_TO_CLICK) {
                    completed = true;
                    if (CONFIG.AUTO_SUBMIT) submitAndStop();
                    else window.__seatScannerStop(true);
                    return;
                }
            }
        }

        if (clickedGroups === 0) {
            console.log(`⏳ No consecutive groups found (rows ${from}..${to} | seats ${CONFIG.SEAT_FROM ?? "-"}..${CONFIG.SEAT_TO ?? "-"})`);
        }
    }

    // کنترل‌ها
    window.__seatScannerStop = function (loud = false) {
        if (submitTimer !== null) {
            clearTimeout(submitTimer);
            submitTimer = null;
        }
        if (intervalId !== null) {
            clearInterval(intervalId);
            intervalId = null;
        }
        if (loud) console.log("⏹️ Scanner/automation completely stopped.");
    };

    window.__seatScannerStart = function () {
        if (submitted || completed) {
            console.log("Selection limit reached or submission attempted; review manually before starting a new page.");
            return;
        }
        if (intervalId) {
            console.log("Scanner is already active.");
            return;
        }
        intervalId = setInterval(scanOnce, CONFIG.SCAN_INTERVAL_MS);
        scanOnce();
        console.log("▶️ Scanner started. To stop: __seatScannerStop()");
    };

    window.__clearSeatMemory = function () {
        clickedGroupsMemory.clear();
        console.log("🧹 Selected groups memory cleared.");
    };

    // شروع خودکار
    window.__seatScannerStart();
})();