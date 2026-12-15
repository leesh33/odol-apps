(function () {
  "use strict";

  var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));
  var pills = Array.prototype.slice.call(document.querySelectorAll(".pill"));
  var note = document.getElementById("statusNote");
  var dialog = document.getElementById("lightbox");
  var lbImg = document.getElementById("lbImg");
  var lbName = document.getElementById("lbName");
  var lbCount = document.getElementById("lbCount");
  var lbDots = document.getElementById("lbDots");
  var lbView = document.getElementById("lbView");

  /* ---- category counts (kept in sync with the cards) ---- */
  pills.forEach(function (pill) {
    var key = pill.getAttribute("data-filter");
    var n = key === "all" ? cards.length : cards.filter(function (c) {
      return c.getAttribute("data-cat") === key;
    }).length;
    var slot = pill.querySelector(".count");
    if (slot) slot.textContent = String(n);
  });

  /* ---- filters ---- */
  function applyFilter(key) {
    pills.forEach(function (p) {
      var on = p.getAttribute("data-filter") === key;
      p.classList.toggle("is-active", on);
      p.setAttribute("aria-pressed", on ? "true" : "false");
    });
    cards.forEach(function (card) {
      var show = key === "all" || card.getAttribute("data-cat") === key;
      card.classList.toggle("is-hidden", !show);
    });
    if (note) note.hidden = key !== "all";
  }

  pills.forEach(function (pill) {
    pill.addEventListener("click", function () {
      applyFilter(pill.getAttribute("data-filter"));
    });
  });

  /* ---- screenshot lightbox (한 카드의 화면 묶음을 넘겨 본다) ---- */
  var PLACEHOLDER = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";

  var lbGallery = null;   /* { name, images: [HTMLImageElement] } */
  var lbIndex = 0;
  var lbDotsKey = "";

  function lbPaint() {
    if (!lbGallery) return;
    var imgs = lbGallery.images;
    var img = imgs[lbIndex];
    if (!img) return;
    lbImg.src = img.currentSrc || img.src;
    lbImg.alt = img.alt || (lbGallery.name + " 앱 화면");
    lbName.textContent = lbGallery.name;
    lbCount.textContent = (lbIndex + 1) + " / " + imgs.length;

    var multi = imgs.length > 1;
    var prev = dialog.querySelector("[data-lbprev]");
    var next = dialog.querySelector("[data-lbnext]");
    if (prev) prev.hidden = !multi;
    if (next) next.hidden = !multi;
    lbDots.hidden = !multi;

    var key = lbGallery.name + "·" + imgs.length;
    if (key !== lbDotsKey) {
      lbDotsKey = key;
      lbDots.textContent = "";
      imgs.forEach(function (_, k) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "dot";
        b.setAttribute("aria-label", (k + 1) + "번째 화면");
        b.addEventListener("click", function (e) { e.stopPropagation(); lbGo(k); });
        lbDots.appendChild(b);
      });
    }
    Array.prototype.forEach.call(lbDots.children, function (dot, k) {
      var on = k === lbIndex;
      dot.classList.toggle("is-active", on);
      if (on) dot.setAttribute("aria-current", "true");
      else dot.removeAttribute("aria-current");
    });
  }

  function lbGo(i) {
    if (!lbGallery) return;
    var n = lbGallery.images.length;
    lbIndex = ((i % n) + n) % n;
    lbPaint();
  }

  function openShot(gallery, index) {
    if (!dialog || !lbImg || !lbGalleryIsReady(gallery)) return;
    lbGallery = gallery;
    lbIndex = index % gallery.images.length;
    lbPaint();
    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
    document.body.style.overflow = "hidden";
  }

  function lbGalleryIsReady(gallery) {
    return !!gallery && !!gallery.images && gallery.images.length > 0;
  }

  function closeShot() {
    if (!dialog) return;
    if (typeof dialog.close === "function" && dialog.open) {
      dialog.close();
    } else {
      dialog.removeAttribute("open");
    }
    lbGallery = null;
    lbDotsKey = "";
    lbImg.src = PLACEHOLDER;
    document.body.style.overflow = "";
  }

  /* ---- swipeable screenshot carousels ---- */
  document.querySelectorAll(".stage").forEach(function (stage) {
    var visual = stage.closest(".visual") || stage;
    var rail = stage.querySelector(".rail");
    if (!rail) return;
    var slides = Array.prototype.slice.call(rail.querySelectorAll(".slide"));
    if (!slides.length) return;

    var dots = Array.prototype.slice.call(visual.querySelectorAll(".dot"));
    var prev = stage.querySelector(".nav.prev");
    var next = stage.querySelector(".nav.next");
    var name = stage.getAttribute("data-name") || "앱";
    var images = slides.map(function (s) { return s.querySelector("img"); }).filter(Boolean);
    var gallery = { name: name, images: images };
    var index = 0;

    function mark(i) {
      index = ((i % slides.length) + slides.length) % slides.length;
      dots.forEach(function (dot, k) {
        var on = k === index;
        dot.classList.toggle("is-active", on);
        dot.tabIndex = on ? 0 : -1;
        if (on) {
          dot.setAttribute("aria-current", "true");
        } else {
          dot.removeAttribute("aria-current");
        }
      });
    }

    function goTo(i, smooth) {
      var w = rail.clientWidth || 1;
      var target = ((i % slides.length) + slides.length) % slides.length;
      mark(target);
      if (typeof rail.scrollTo === "function") {
        rail.scrollTo({ left: target * w, behavior: smooth === false ? "auto" : "smooth" });
      } else {
        rail.scrollLeft = target * w;
      }
    }

    var ticking = false;
    rail.addEventListener("scroll", function () {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(function () {
        ticking = false;
        var w = rail.clientWidth || 1;
        var i = Math.round(rail.scrollLeft / w);
        if (i !== index) mark(i);
      });
    }, { passive: true });

    if (prev) prev.addEventListener("click", function (e) { e.stopPropagation(); goTo(index - 1); });
    if (next) next.addEventListener("click", function (e) { e.stopPropagation(); goTo(index + 1); });
    dots.forEach(function (dot, k) {
      dot.addEventListener("click", function (e) { e.stopPropagation(); goTo(k); });
      dot.addEventListener("keydown", function (e) {
        if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
        e.preventDefault();
        var n = (k + (e.key === "ArrowRight" ? 1 : -1) + dots.length) % dots.length;
        goTo(n);
        dots[n].focus();
      });
    });

    function openCurrent() {
      openShot(gallery, index);
    }

    var startX = 0, startY = 0, dragged = false;
    rail.addEventListener("pointerdown", function (e) {
      startX = e.clientX; startY = e.clientY; dragged = false;
    });
    rail.addEventListener("pointermove", function (e) {
      if (Math.abs(e.clientX - startX) > 8 || Math.abs(e.clientY - startY) > 8) dragged = true;
    });
    rail.addEventListener("click", function () {
      if (dragged) { dragged = false; return; }
      openCurrent();
    });
    rail.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { e.preventDefault(); goTo(index + 1); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); goTo(index - 1); }
      else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openCurrent(); }
    });

    window.addEventListener("resize", function () {
      rail.scrollTo ? rail.scrollTo({ left: index * (rail.clientWidth || 1), behavior: "auto" })
                    : (rail.scrollLeft = index * (rail.clientWidth || 1));
    });

    mark(0);
  });

  if (dialog) {
    dialog.addEventListener("click", function (e) {
      if (e.target === dialog) closeShot();
    });
    dialog.addEventListener("close", function () {
      lbGallery = null;
      lbDotsKey = "";
      document.body.style.overflow = "";
      lbImg.src = PLACEHOLDER;
    });
    var closeBtn = dialog.querySelector("[data-close]");
    if (closeBtn) closeBtn.addEventListener("click", closeShot);

    var lbPrevBtn = dialog.querySelector("[data-lbprev]");
    var lbNextBtn = dialog.querySelector("[data-lbnext]");
    if (lbPrevBtn) lbPrevBtn.addEventListener("click", function (e) { e.stopPropagation(); lbGo(lbIndex - 1); });
    if (lbNextBtn) lbNextBtn.addEventListener("click", function (e) { e.stopPropagation(); lbGo(lbIndex + 1); });

    dialog.addEventListener("keydown", function (e) {
      if (!lbGallery) return;
      if (e.key === "ArrowRight") { e.preventDefault(); lbGo(lbIndex + 1); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); lbGo(lbIndex - 1); }
    });

    /* 라이트박스 안에서도 좌우로 문지르면 넘어간다 */
    var lbX = 0, lbY = 0, lbDown = false;
    var swipeTarget = lbView || dialog;
    swipeTarget.addEventListener("pointerdown", function (e) {
      if (!lbGallery) return;
      lbX = e.clientX;
      lbY = e.clientY;
      lbDown = true;
    });
    swipeTarget.addEventListener("pointerup", function (e) {
      if (!lbDown) return;
      lbDown = false;
      var dx = e.clientX - lbX;
      var dy = e.clientY - lbY;
      if (Math.abs(dx) < 44 || Math.abs(dx) < Math.abs(dy) * 1.2) return;
      lbGo(lbIndex + (dx < 0 ? 1 : -1));
    });
    swipeTarget.addEventListener("pointercancel", function () { lbDown = false; });
  }

  /* ---- feature dialog (앱별 주요 기능) ---- */
  var FEATURES = {
    footballcoach: {
      kicker: "풋볼코치 · Footballcoach",
      lead: "하부리그 무명 감독에서 시작해 시즌을 이어가는 축구 감독 시뮬레이션입니다. 하루씩 경기를 준비하고, 우승과 승격으로 평판을 쌓으면 더 큰 구단의 제안이 옵니다.",
      features: [
        ["하루씩 흘러가는 감독 생활", "오늘 카드 하나에서 다음 경기를 준비하고 하루를 넘깁니다. 경기일에는 같은 버튼이 경기 준비로 바뀝니다."],
        ["2D 도트 피치 실시간 지휘", "경기는 도트 그래픽으로 실시간 진행됩니다. 1배속으로 전술을 읽고 4배속으로 몰아붙입니다."],
        ["하프타임 지시와 교체 카드 5장", "체력이 떨어진 선수를 바꾸고 수비 라인과 압박 강도를 조정합니다. 집중 수비·전원 공격·시간 끌기도 경기 중에 지시합니다."],
        ["이적시장 협상", "유망주를 영입하며 이적료·주급·계약 옵션(보너스, 바이아웃)을 에이전트와 협상합니다."],
        ["구단 살림과 시설", "티켓 가격과 스폰서, 월간 장부와 주급 한도를 관리하고 훈련장·스카우트 센터·의료실·유스 아카데미를 키웁니다."],
        ["29개국 가상 리그와 대회", "리그와 플레이오프, 국내 컵과 대륙대회, 국가대표 감독 제안까지 이어집니다. 승격과 강등, 재계약과 은퇴로 스쿼드가 세대를 넘습니다."],
        ["이름 편집기와 세계 공유 코드", "구단·리그 이름과 약칭, 홈구장, 대표색을 직접 바꿉니다. 바꾼 세계는 코드로 주고받습니다."],
        ["기록으로 남는 커리어", "시즌이 끝나면 감독 연대기가 한 편의 글로 남고, 쌓인 성향에 따라 나만의 축구 별칭이 붙습니다. 은퇴하면 명예의 전당 요약이 열립니다."]
      ]
    },
    life: {
      kicker: "인생 한 턴 · Life Turn",
      lead: "한 달에 한 번씩 찾아오는 선택지로 1살부터 80살까지 살아가는 턴제 인생 시뮬레이션입니다. 어린 시절에 고른 선택이 학창 시절과 직장, 노년까지 이어집니다.",
      features: [
        ["매달 찾아오는 선택 하나", "2~4개의 선택지 중 하나를 고르면 체력·멘탈·매력·호감도·역량·행운·재산이 함께 움직입니다."],
        ["이어지는 인과", "어린 시절의 선택이 학창 시절과 직장, 노년까지 플래그로 이어져 다른 사건을 엽니다."],
        ["네 가지 출발선", "평범한 시작 · 90년대생 · 재벌가 막내 · 흙수저. 같은 사건도 출발선이 다르면 다르게 흘러갑니다."],
        ["일곱 가지 시작 나이", "1세 출산부터 8·14·17·20·25·35세까지, 인생의 어느 지점에서든 새로 시작합니다."],
        ["나이 따라 자라는 캐릭터", "나이와 상태에 맞춰 모습이 바뀝니다. 체력이 떨어지면 다크서클이, 재산이 1억을 넘으면 왕관이 붙습니다."],
        ["미션, 칭호, 엔딩 카드", "나이대마다 주어지는 미션을 달성하면 보너스 능력치를 받고, 인생을 마치면 칭호가 붙은 엔딩 카드가 남습니다."],
        ["명예의 전당과 가문 이어받기", "끝낸 인생은 전당에 남고, 재산과 재능을 물려받아 다음 인생을 시작할 수 있습니다."],
        ["익명 랭킹, 오프라인 플레이", "최고 기록을 익명으로 올려 다른 인생과 견줘 보세요. 기록은 기기에 저장돼 인터넷 없이도 이어지고, 로그인은 기기를 바꿀 때만 하면 됩니다."]
      ]
    },
    samguk: {
      kicker: "삼국 한 턴 · Samguk",
      lead: "184년 황건의 난부터 251년 영웅집결까지, 군주를 골라 42개 성을 두고 겨루는 턴제 삼국 전략 게임입니다. 한 달에 한 번 명령을 내려 천하통일을 노립니다.",
      features: [
        ["시나리오 12종", "184년 황건의 난부터 251년 영웅집결까지. 조조·유비·손권 같은 군주로 시작하거나, 이름·깃발·능력치를 정해 신군주로 새 세력을 세웁니다."],
        ["성 42곳, 자라는 규모", "낙양·장안·허창·건업·성도 등 전국 42성. 소형부터 특대형까지, 농업·상업·수리와 치안을 채우면 성이 한 단계 승격합니다."],
        ["장수 372명", "통솔·무력·지력·정치·매력과 병과·특기·진형이 모두 다릅니다. 대화로 등용하고, 포상으로 충성을 다지고, 공적으로 승급시킵니다."],
        ["내정과 교역", "개발·상업·치안·수리·징병·훈련·탐색·등용·포상·수송에 교역까지. 달마다 흔들리는 쌀 시세를 보며 사고팔 수 있습니다."],
        ["외교와 계략", "우호도를 쌓아 동맹(12개월)·정전(6개월)을 맺고, 이간계·정탐·유언비어로 상대를 흔듭니다."],
        ["11×8 격자 전투", "정면 ×1.00 · 측면 ×1.25 · 배후 ×1.50에 진형·병종 상성이 겹쳐 피해가 갈립니다. 화계·혼란·고무·치료·수계·낙석과 일기토도 있습니다."],
        ["진형 11종과 참모", "학익·어린·봉시·방원·장사·언월·추행·구행·형액·안행·수진. 스승 장수에게 배우고, 지력이 가장 높은 장수를 참모로 앉힙니다."],
        ["보물, 위임, 저장", "적토마·의천검·청룡언월도 등 보물 14종을 장수에게 수여하고, 성마다 내정·군사를 위임합니다. 자동 저장에 수동 슬롯 3개."]
      ]
    },
    reelpin: {
      kicker: "릴스핀 · Reelspin",
      lead: "인스타그램 릴스와 유튜브 쇼츠에서 본 맛집·카페를 내 지도에 핀으로 저장하고, 그 동네에 도착하면 알려 주는 앱입니다.",
      features: [
        ["링크만 붙여 넣으면 저장", "제목·설명·자막에서 가게를 찾아내고, 카카오·네이버 지도로 위치까지 확인합니다."],
        ["사진으로 찾기", "화면 캡처나 가게 사진을 올리면 어디인지 찾아 줍니다."],
        ["내 지도가 한눈에", "분류 색과 방문 여부, 검색어로 걸러 보고 목록으로도 봅니다."],
        ["가까이 가면 알려 줘요", "반경을 정해 두면 그 동네에 도착했을 때 저장한 가게를 알려 줍니다."],
        ["한 줄 메모와 방문 기록", "가게마다 메모를 남기고, 다녀온 곳은 가봤어요로 표시합니다."],
        ["컬렉션으로 묶고 공유", "동네별·테마별로 묶어 링크 하나로 친구에게 보냅니다."],
        ["여러 기기에서 같은 지도", "로그인하면 중복 없이 기기끼리 맞춰 집니다."],
        ["나만의 분류", "분류 이름과 색을 내 방식대로 바꿉니다."]
      ]
    }
  };

  var featuresDialog = document.getElementById("featuresDialog");
  var featuresKicker = document.getElementById("featuresKicker");
  var featuresTitle = document.getElementById("featuresTitle");
  var featuresLead = document.getElementById("featuresLead");
  var featuresList = document.getElementById("featuresList");
  var lastFeatureTrigger = null;

  function renderFeatures(key) {
    var data = FEATURES[key];
    if (!data || !featuresList) return false;
    featuresKicker.textContent = data.kicker;
    featuresTitle.textContent = "주요 기능 " + data.features.length + "가지";
    featuresLead.textContent = data.lead;
    featuresList.textContent = "";
    data.features.forEach(function (f) {
      var li = document.createElement("li");
      var title = document.createElement("span");
      title.className = "f-title";
      title.textContent = f[0];
      var desc = document.createElement("span");
      desc.className = "f-desc";
      desc.textContent = f[1];
      li.appendChild(title);
      li.appendChild(desc);
      featuresList.appendChild(li);
    });
    return true;
  }

  function closeFeatures() {
    if (!featuresDialog) return;
    if (typeof featuresDialog.close === "function" && featuresDialog.open) {
      featuresDialog.close();
    } else {
      featuresDialog.removeAttribute("open");
      document.body.style.overflow = "";
    }
  }

  document.querySelectorAll("[data-features]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!featuresDialog) return;
      if (!renderFeatures(btn.getAttribute("data-features"))) return;
      lastFeatureTrigger = btn;
      if (typeof featuresDialog.showModal === "function") {
        featuresDialog.showModal();
      } else {
        featuresDialog.setAttribute("open", "");
      }
      document.body.style.overflow = "hidden";
      featuresDialog.scrollTop = 0;
      if (featuresList) featuresList.scrollTop = 0;
      updateFeatureScroll();
    });
  });

  function updateFeatureScroll() {
    if (!featuresList || !featuresDialog) return;
    var hidden = featuresList.scrollHeight - featuresList.scrollTop - featuresList.clientHeight;
    featuresDialog.classList.toggle("is-scroll", hidden > 4);
  }

  if (featuresList) featuresList.addEventListener("scroll", updateFeatureScroll);

  if (featuresDialog) {
    featuresDialog.addEventListener("click", function (e) {
      var r = featuresDialog.getBoundingClientRect();
      var inside = e.clientX >= r.left && e.clientX <= r.right &&
                   e.clientY >= r.top && e.clientY <= r.bottom;
      if (!inside) closeFeatures();
    });
    featuresDialog.addEventListener("close", function () {
      document.body.style.overflow = "";
      if (lastFeatureTrigger) lastFeatureTrigger.focus();
    });
    var fClose = featuresDialog.querySelector("[data-fclose]");
    if (fClose) fClose.addEventListener("click", closeFeatures);
  }

  /* ---- 누적 방문 · 앱별 클릭 수 (Supabase, 익명) ---- */
  var STATS_URL = "https://zdcdvjlssncsawpqsjwe.supabase.co/rest/v1/rpc/";
  var STATS_KEY = "sb_publishable_pLkbspw3eIAOO41uVSr-tA_9Asecqzq";
  var VISITOR_KEY = "odolApps.visitor.v1";
  var VISITOR_PATTERN = /^[A-Za-z0-9_-]{8,64}$/;
  var visitSlot = document.getElementById("visitStats");
  var visitsPainted = false;
  var visitorId = "";

  function getVisitorId() {
    if (visitorId) return visitorId;
    var saved = "";
    try { saved = window.localStorage.getItem(VISITOR_KEY) || ""; } catch (e) { /* 프라이버시 모드 */ }
    if (!VISITOR_PATTERN.test(saved)) {
      try {
        saved = (window.crypto && window.crypto.randomUUID)
          ? window.crypto.randomUUID()
          : "odol-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 10);
      } catch (e) { saved = ""; }
      if (!VISITOR_PATTERN.test(saved)) saved = "odol-" + Date.now().toString(36) + "-00000000";
      try { window.localStorage.setItem(VISITOR_KEY, saved); } catch (e) { /* 이번 실행만 */ }
    }
    visitorId = saved;
    return saved;
  }

  function statsCall(name, body, keepalive) {
    if (typeof window.fetch !== "function") return null;
    return window.fetch(STATS_URL + name, {
      method: "POST",
      keepalive: !!keepalive,
      headers: {
        apikey: STATS_KEY,
        Authorization: "Bearer " + STATS_KEY,
        "Content-Type": "application/json"
      },
      body: JSON.stringify(body || {})
    });
  }

  function jsonOrNull(res) {
    return res && res.ok ? res.json() : null;
  }

  function fmt(n) {
    var v = Number(n);
    return (isFinite(v) ? v : 0).toLocaleString("ko-KR");
  }

  /* 푸터: 오늘 N명 · 누적 N명 · 총 N회 (오늘 = 한국 시간 자정 기준) */
  function paintVisits(today, visitors, views) {
    if (!visitSlot || typeof visitors !== "number") return;
    visitsPainted = true;
    var parts = [];
    if (typeof today === "number") parts.push("오늘 " + fmt(today) + "명");
    parts.push("누적 " + fmt(visitors) + "명");
    if (typeof views === "number") parts.push("총 " + fmt(views) + "회");
    visitSlot.innerHTML = parts.map(function (p) {
      return '<span class="vseg">' + p + "</span>";
    }).join('<span class="vsep" aria-hidden="true">·</span>');
  }

  var clickSlots = {};
  Array.prototype.forEach.call(document.querySelectorAll(".card[data-app]"), function (card) {
    var appId = card.getAttribute("data-app");
    var slot = card.querySelector("[data-clicks]");
    if (appId && slot) clickSlots[appId] = slot;
  });

  function paintClicks(appId, n) {
    var slot = clickSlots[appId];
    if (!slot) return;
    slot.textContent = fmt(n);
  }

  Array.prototype.forEach.call(document.querySelectorAll(".card[data-app]"), function (card) {
    var appId = card.getAttribute("data-app");
    Array.prototype.forEach.call(card.querySelectorAll(".actions a[href]"), function (link) {
      link.addEventListener("click", function () {
        var sent = statsCall("odol_apps_click", { p_app_id: appId }, true);
        if (!sent) return;
        sent.then(jsonOrNull).then(function (data) {
          if (data && typeof data.clicks === "number") paintClicks(appId, data.clicks);
        }).catch(function () { /* 숫자는 다음 방문에 맞춰진다 */ });
      });
    });
  });

  (function loadStats() {
    var visit = statsCall("odol_apps_visit", { p_visitor_id: getVisitorId() });
    if (visit) {
      visit.then(jsonOrNull).then(function (data) {
        if (data && data.ok) paintVisits(data.today_visitors, data.visitors, data.views);
      }).catch(function () {});
    }

    var stats = statsCall("odol_apps_stats", {});
    if (stats) {
      stats.then(jsonOrNull).then(function (data) {
        if (!data) return;
        if (data.clicks) {
          Object.keys(clickSlots).forEach(function (appId) {
            paintClicks(appId, Number(data.clicks[appId] || 0));
          });
        }
        if (!visitsPainted) paintVisits(data.today_visitors, data.visitors, data.views);
      }).catch(function () {});
    }
  })();

  /* ---- 맨 위로 (스크롤을 내리면 나타난다) ---- */
  var toTop = document.getElementById("toTop");
  if (toTop) {
    var toTopOn = false;
    function syncToTop() {
      var on = (window.pageYOffset || document.documentElement.scrollTop || 0) > 420;
      if (on === toTopOn) return;
      toTopOn = on;
      if (on) {
        toTop.hidden = false;
        window.requestAnimationFrame(function () { toTop.classList.add("is-on"); });
      } else {
        toTop.classList.remove("is-on");
        toTop.hidden = true;
      }
    }
    window.addEventListener("scroll", syncToTop, { passive: true });
    toTop.addEventListener("transitionend", function () {
      if (!toTopOn) toTop.hidden = true;
    });
    toTop.addEventListener("click", function () {
      var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (typeof window.scrollTo === "function") {
        window.scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" });
      } else {
        window.scrollTo(0, 0);
      }
      var brand = document.querySelector(".brand");
      if (brand) brand.focus({ preventScroll: true });
    });
    syncToTop();
  }

  /* ---- marquee runs on CSS only ---- */
})();
