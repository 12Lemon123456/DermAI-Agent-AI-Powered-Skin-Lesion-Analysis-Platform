(function () {
  const API_BASE = window.API_BASE || "";

  const dropZone = document.getElementById("dropZone");
  const fileInput = document.getElementById("fileInput");
  const analyzeBtn = document.getElementById("analyzeBtn");
  const inputPlaceholder = document.getElementById("inputPlaceholder");
  const inputFileName = document.getElementById("inputFileName");
  const welcomeSection = document.getElementById("welcomeSection");
  const resultsSection = document.getElementById("resultsSection");
  const statusEl = document.getElementById("status");
  const preview = document.getElementById("preview");
  const singlePreview = document.getElementById("singlePreview");
  const previewStrip = document.getElementById("previewStrip");
  const maskImg = document.getElementById("maskImg");
  const probImg = document.getElementById("probImg");
  const cardMask = document.getElementById("cardMask");
  const cardProb = document.getElementById("cardProb");
  const reportText = document.getElementById("reportText");
  const doSegEl = document.getElementById("doSeg");
  const doClfEl = document.getElementById("doClf");
  const btnNewChat = document.getElementById("btnNewChat");
  const btnSaveResult = document.getElementById("btnSaveResult");
  const btnContinueAnalyze = document.getElementById("btnContinueAnalyze");
  const btnBackToList = document.getElementById("btnBackToList");

  let currentFiles = [];
  let lastAnalyzeResults = [];
  let viewingMultiDetailIndex = null;
  let lastReportText = "";
  let lastFileName = "";
  let lastReportForChat = null;
  let previewStripUrls = [];

  function setStatus(msg, type) {
    statusEl.textContent = msg;
    statusEl.className = "status " + (type || "");
  }

  var MAX_FILE_SIZE_MB = 15;
  function setFiles(files) {
    previewStripUrls.forEach(function (u) { URL.revokeObjectURL(u); });
    previewStripUrls = [];
    var filtered = Array.from(files).filter(function (f) { return f.size <= MAX_FILE_SIZE_MB * 1024 * 1024; });
    var dropped = files.length - filtered.length;
    if (dropped > 0) setStatus("已过滤 " + dropped + " 张超过 " + MAX_FILE_SIZE_MB + "MB 的图片", "error");
    currentFiles = filtered;
    analyzeBtn.disabled = currentFiles.length === 0;
    const n = currentFiles.length;
    if (n === 0) {
      setStatus(dropped > 0 ? "请选择 " + MAX_FILE_SIZE_MB + "MB 以内的图片" : "请选择图片");
      if (inputPlaceholder) inputPlaceholder.style.display = "";
      if (inputFileName) { inputFileName.textContent = ""; inputFileName.style.display = "none"; }
      if (preview) preview.removeAttribute("src");
      if (singlePreview) singlePreview.style.display = "";
      if (previewStrip) { previewStrip.style.display = "none"; previewStrip.innerHTML = ""; }
      return;
    }
    setStatus(n > 1 ? "已选择 " + n + " 张图片" : "已选择: " + currentFiles[0].name);
    if (inputPlaceholder) inputPlaceholder.style.display = "none";
    if (inputFileName) {
      inputFileName.textContent = n > 1 ? n + " 张图片" : files[0].name;
      inputFileName.style.display = "";
    }
    if (n > 1 && previewStrip) {
      if (singlePreview) singlePreview.style.display = "none";
      previewStrip.style.display = "flex";
      previewStrip.innerHTML = "";
      files.forEach(function (f) {
        const url = URL.createObjectURL(f);
        previewStripUrls.push(url);
        const img = document.createElement("img");
        img.src = url;
        img.alt = f.name;
        previewStrip.appendChild(img);
      });
    } else {
      if (singlePreview) singlePreview.style.display = "";
      if (previewStrip) previewStrip.style.display = "none";
      if (preview) {
        preview.src = files.length ? URL.createObjectURL(files[0]) : "";
        preview.alt = files.length ? files[0].name : "预览";
      }
    }
  }

  function resetConversation() {
    lastReportForChat = null;
    if (chatMessages) chatMessages.innerHTML = "";
    previewStripUrls.forEach(function (u) { URL.revokeObjectURL(u); });
    previewStripUrls = [];
    currentFiles = [];
    lastAnalyzeResults = [];
    viewingMultiDetailIndex = null;
    if (btnBackToList) btnBackToList.style.display = "none";
    analyzeBtn.disabled = true;
    setStatus("");
    if (inputPlaceholder) inputPlaceholder.style.display = "";
    if (inputFileName) {
      inputFileName.textContent = "";
      inputFileName.style.display = "none";
    }
    if (preview) preview.removeAttribute("src");
    if (singlePreview) { singlePreview.style.display = ""; singlePreview.classList.remove("msg-preview--current"); }
    if (previewStrip) { previewStrip.style.display = "none"; previewStrip.innerHTML = ""; }
    welcomeSection.hidden = false;
    resultsSection.hidden = true;
  }

  // 新对话
  if (btnNewChat) btnNewChat.addEventListener("click", resetConversation);

  dropZone.addEventListener("click", (e) => {
    if (e.target === fileInput || e.target.closest(".input-send")) return;
    fileInput.click();
  });
  document.getElementById("triggerUpload")?.addEventListener("click", (e) => {
    e.preventDefault();
    e.stopPropagation();
    fileInput.click();
  });
  fileInput.addEventListener("change", (e) => {
    const list = e.target.files;
    if (list && list.length) setFiles(Array.from(list));
    e.target.value = "";
  });

  document.addEventListener("keydown", function (e) {
    if (e.key !== "Enter") return;
    var active = document.activeElement;
    if (active && (active.tagName === "INPUT" || active.tagName === "TEXTAREA") && active.type !== "file") return;
    e.preventDefault();
    if (currentFiles.length > 0 && !analyzeBtn.disabled) {
      runAnalyze();
    } else {
      fileInput.click();
    }
  });

  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    const files = e.dataTransfer.files;
    if (files && files.length) {
      const images = Array.from(files).filter((f) => f.type.startsWith("image/"));
      if (images.length) setFiles(images);
    }
  });

  // 药丸按钮：切换分析模式（仅带 data-mode 的生效）
  document.querySelectorAll(".pill[data-mode]").forEach((el) => {
    el.addEventListener("click", () => {
      document.querySelectorAll(".pill[data-mode]").forEach((p) => p.classList.remove("active"));
      el.classList.add("active");
      const mode = el.getAttribute("data-mode");
      if (mode === "all") {
        doSegEl.checked = true;
        doClfEl.checked = true;
      } else if (mode === "clf") {
        doSegEl.checked = false;
        doClfEl.checked = true;
      } else if (mode === "seg") {
        doSegEl.checked = true;
        doClfEl.checked = false;
      } else if (mode === "report") {
        doSegEl.checked = true;
        doClfEl.checked = true;
      }
    });
  });
  document.querySelector(".pill[data-mode='all']")?.classList.add("active");

  // 推荐卡片：上传类打开选图并设模式；知识类打开说明
  const KNOWLEDGE_7CLASSES = {
    title: "皮肤病变 7 类有哪些？如何区分 mel 与 nv？",
    body: "本系统采用 HAM10000 七类皮肤病变分类：\n\n" +
      "· akiec - 光化性角化病\n· bcc - 基底细胞癌\n· bkl - 良性角化病\n· df - 皮肤纤维瘤\n· mel - 黑色素瘤\n· nv - 色素痣\n· vasc - 血管病变\n\n" +
      "区分 mel（黑色素瘤）与 nv（色素痣）：黑色素瘤多为恶性，形状不对称、边缘不规则、颜色不均、直径可增大；色素痣多为良性，边界清晰、颜色较均匀。AI 给出的置信度与各类概率可供参考，建议高不确定性时进行病理复核。"
  };
  const KNOWLEDGE_CONFIDENCE = {
    title: "如何解读置信度与复核建议？",
    body: "· 置信度：模型对当前诊断类别的把握程度，越高越可信。\n\n" +
      "· 概率图：各类别概率分布，可看出是否有相近的备选诊断。\n\n" +
      "· 需人工复核：当最高置信度低于设定阈值，或模型判断存在不确定性时，会建议由医生复核。\n\n" +
      "· 建议：将置信度与临床信息结合使用，不作为唯一诊断依据。"
  };
  document.querySelectorAll(".suggestion-card").forEach((el) => {
    el.addEventListener("click", function () {
      const prompt = this.getAttribute("data-prompt");
      if (prompt === "knowledge-7classes") {
        openOverlay(KNOWLEDGE_7CLASSES.title, KNOWLEDGE_7CLASSES.body);
        return;
      }
      if (prompt === "knowledge-confidence") {
        openOverlay(KNOWLEDGE_CONFIDENCE.title, KNOWLEDGE_CONFIDENCE.body);
        return;
      }
      if (prompt === "upload-clf") {
        document.querySelector(".pill[data-mode='clf']")?.click();
        fileInput.click();
        return;
      }
      if (prompt === "upload-seg") {
        document.querySelector(".pill[data-mode='seg']")?.click();
        fileInput.click();
        return;
      }
      if (prompt === "upload-all") {
        document.querySelector(".pill[data-mode='all']")?.click();
        fileInput.click();
      }
    });
  });

  analyzeBtn.addEventListener("click", runAnalyze);

  // 弹层：知识 / 设置 / 历史（仅在有内容时显示）
  const overlay = document.getElementById("overlay");
  const overlayBackdrop = document.getElementById("overlayBackdrop");
  const overlayClose = document.getElementById("overlayClose");
  const overlayTitle = document.getElementById("overlayTitle");
  const overlayBody = document.getElementById("overlayBody");
  if (overlay) overlay.hidden = true;

  function openOverlay(title, bodyHtmlOrEl) {
    if (!overlay) return;
    var hasContent = (title != null && title !== "") || (bodyHtmlOrEl != null && (typeof bodyHtmlOrEl === "string" ? bodyHtmlOrEl.length > 0 : bodyHtmlOrEl.nodeType));
    if (!hasContent) return;
    overlayTitle.textContent = (title != null && title !== "") ? title : "说明";
    overlayBody.innerHTML = "";
    if (typeof bodyHtmlOrEl === "string") {
      const pre = document.createElement("pre");
      pre.className = "overlay-text";
      pre.textContent = bodyHtmlOrEl;
      overlayBody.appendChild(pre);
    } else if (bodyHtmlOrEl && bodyHtmlOrEl.nodeType) {
      overlayBody.appendChild(bodyHtmlOrEl);
    }
    overlay.hidden = false;
  }

  function closeOverlay() {
    if (overlay) overlay.hidden = true;
  }

  if (overlayBackdrop) overlayBackdrop.addEventListener("click", closeOverlay);
  if (overlayClose) overlayClose.addEventListener("click", closeOverlay);

  // @ 下拉
  const triggerAt = document.getElementById("triggerAt");
  const atDropdownWrap = document.getElementById("atDropdownWrap");
  const atDropdown = document.getElementById("atDropdown");
  if (triggerAt && atDropdownWrap) {
    triggerAt.addEventListener("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      atDropdownWrap.style.display = atDropdownWrap.style.display === "none" ? "block" : "none";
      if (document.getElementById("tipsPopover")) document.getElementById("tipsPopover").style.display = "none";
    });
    atDropdown?.querySelectorAll(".dropdown-item").forEach((btn) => {
      btn.addEventListener("click", function () {
        const mode = this.getAttribute("data-at");
        document.querySelectorAll(".pill[data-mode]").forEach((p) => p.classList.remove("active"));
        const pill = document.querySelector(".pill[data-mode='" + mode + "']");
        if (pill) pill.classList.add("active");
        if (mode === "all") { doSegEl.checked = true; doClfEl.checked = true; }
        else if (mode === "clf") { doSegEl.checked = false; doClfEl.checked = true; }
        else if (mode === "seg") { doSegEl.checked = true; doClfEl.checked = false; }
        atDropdownWrap.style.display = "none";
        fileInput.click();
      });
    });
  }
  document.addEventListener("click", function (e) {
    if (triggerAt && triggerAt.contains(e.target)) return;
    if (atDropdownWrap && atDropdownWrap.contains(e.target)) return;
    if (triggerTips && triggerTips.contains(e.target)) return;
    if (tipsPopover && tipsPopover.contains(e.target)) return;
    if (atDropdownWrap) atDropdownWrap.style.display = "none";
    if (tipsPopover) tipsPopover.style.display = "none";
  });
  if (atDropdownWrap) atDropdownWrap.addEventListener("click", function (e) { e.stopPropagation(); });

  // 💡 提示
  const triggerTips = document.getElementById("triggerTips");
  const tipsPopover = document.getElementById("tipsPopover");
  if (triggerTips && tipsPopover) {
    triggerTips.addEventListener("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      tipsPopover.style.display = tipsPopover.style.display === "none" ? "block" : "none";
      if (atDropdownWrap) atDropdownWrap.style.display = "none";
    });
  }
  if (tipsPopover) tipsPopover.addEventListener("click", function (e) { e.stopPropagation(); });

  // 写作 / 图表 / 历史 / 设置
  document.getElementById("pillWriting")?.addEventListener("click", function () {
    document.querySelectorAll(".pill[data-mode]").forEach((p) => p.classList.remove("active"));
    document.querySelector(".pill[data-mode='report']")?.classList.add("active");
    doSegEl.checked = true;
    doClfEl.checked = true;
    setStatus("已切换为生成报告模式，上传影像即可生成完整报告", "success");
    if (welcomeSection) welcomeSection.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  document.getElementById("pillChart")?.addEventListener("click", function () {
    document.querySelectorAll(".pill[data-mode]").forEach((p) => p.classList.remove("active"));
    document.querySelector(".pill[data-mode='clf']")?.classList.add("active");
    doSegEl.checked = false;
    doClfEl.checked = true;
    setStatus("已切换为皮肤分类模式，上传影像后可查看概率图", "success");
    if (welcomeSection) welcomeSection.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  document.getElementById("pillHistory")?.addEventListener("click", function () {
    openHistoryPanel();
  });
  document.getElementById("pillSettings")?.addEventListener("click", function () {
    openSettingsPanel();
  });

  const HISTORY_KEY = "medical_ai_history";
  const SETTINGS_KEY = "medical_ai_settings";
  const MAX_HISTORY = 50;
  const MAX_HISTORY_WITH_MEDIA = 30;

  function createThumbnail(file, maxSize) {
    maxSize = maxSize || 300;
    return new Promise(function (resolve) {
      const url = URL.createObjectURL(file);
      const img = new Image();
      img.onload = function () {
        URL.revokeObjectURL(url);
        const w = img.width;
        const h = img.height;
        let dw = w;
        let dh = h;
        if (w > maxSize || h > maxSize) {
          if (w >= h) {
            dw = maxSize;
            dh = Math.round((h * maxSize) / w);
          } else {
            dh = maxSize;
            dw = Math.round((w * maxSize) / h);
          }
        }
        const canvas = document.createElement("canvas");
        canvas.width = dw;
        canvas.height = dh;
        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, dw, dh);
        try {
          resolve(canvas.toDataURL("image/jpeg", 0.7));
        } catch (e) {
          resolve("");
        }
      };
      img.onerror = function () {
        URL.revokeObjectURL(url);
        resolve("");
      };
      img.src = url;
    });
  }

  function getHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch (e) { return []; }
  }

  function historyEntryLabel(entry, withBatch) {
    var label = (entry.fileName || "未命名") + (entry.className ? " · " + entry.className : "");
    if (withBatch !== false && entry.batchSize && entry.batchSize > 1) {
      label += " · 批量 " + entry.batchSize + " 张";
    }
    return label;
  }

  function pushHistory(entry) {
    let list = getHistory();
    list.unshift(entry);
    list = list.slice(0, MAX_HISTORY);
    for (var i = MAX_HISTORY_WITH_MEDIA; i < list.length; i++) {
      delete list[i].imageDataUrl;
      delete list[i].maskB64;
      delete list[i].probMapB64;
      delete list[i].report;
    }
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(list)); } catch (e) {}
    renderSidebarHistory();
  }

  function showHistoryEntry(entry) {
    if (!entry || !entry.reportText) return;
    lastReportText = entry.reportText;
    lastFileName = entry.fileName || "历史记录";
    lastReportForChat = entry.report || null;
    welcomeSection.hidden = true;
    resultsSection.hidden = false;
    const singleWrap = document.getElementById("singleResultWrap");
    const multiContainer = document.getElementById("multiResultContainer");
    const laymanCard = document.getElementById("laymanCard");
    const reportTextEl = document.getElementById("reportText");
    const previewEl = document.getElementById("preview");
    const singlePreview = document.getElementById("singlePreview");
    const previewStrip = document.getElementById("previewStrip");
    const cardMask = document.getElementById("cardMask");
    const cardProb = document.getElementById("cardProb");
    const maskImg = document.getElementById("maskImg");
    const probBars = document.getElementById("probBars");
    const noMaskMsg = document.getElementById("noMaskMsg");
    const noSegHint = document.getElementById("noSegHint");
    const noProbMsg = document.getElementById("noProbMsg");

    if (singleWrap) singleWrap.style.display = "block";
    if (multiContainer) multiContainer.style.display = "none";
    var byDiseaseInHistory = document.getElementById("multiResultByDisease");
    if (byDiseaseInHistory) byDiseaseInHistory.style.display = "none";

    if (entry.imageDataUrl && previewEl && singlePreview && previewStrip) {
      previewEl.src = entry.imageDataUrl;
      previewEl.alt = entry.fileName || "预览";
      singlePreview.style.display = "";
      singlePreview.classList.add("msg-preview--current");
      previewStrip.style.display = "none";
      previewStrip.innerHTML = "";
    } else {
      if (previewEl) previewEl.removeAttribute("src");
      if (singlePreview) { singlePreview.style.display = ""; singlePreview.classList.remove("msg-preview--current"); }
      if (previewStrip) previewStrip.style.display = "none";
    }

    reportTextEl.textContent = entry.reportText;

    if (entry.report && (entry.report.layman_description || entry.report.layman_suggestions) && laymanCard) {
      const laymanContent = document.getElementById("laymanContent");
      if (laymanContent) {
        laymanContent.innerHTML = "";
        if (entry.report.layman_description) {
          var p = document.createElement("p");
          p.className = "layman-desc";
          p.innerHTML = escapeHtml(entry.report.layman_description).replace(/\n/g, "<br>");
          laymanContent.appendChild(p);
        }
        if (entry.report.layman_suggestions) {
          var p2 = document.createElement("p");
          p2.className = "layman-sugg";
          p2.innerHTML = "建议：<br>" + escapeHtml(entry.report.layman_suggestions).replace(/\n/g, "<br>");
          laymanContent.appendChild(p2);
        }
        if (entry.report.layman_followup) {
          var wrap = document.createElement("div");
          wrap.className = "layman-followup";
wrap.innerHTML = "<span class=\"layman-followup-title\">支持继续提问：您可向医生咨询以下问题（可复制携带就诊）</span>";
        var pre = document.createElement("pre");
        pre.className = "layman-followup-text";
        pre.textContent = entry.report.layman_followup;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn-result layman-followup-copy";
        btn.textContent = "复制问题";
        btn.addEventListener("click", function () {
          navigator.clipboard.writeText(entry.report.layman_followup).then(function () { setStatus("已复制到剪贴板", "success"); }).catch(function () { setStatus("复制失败", "error"); });
        });
        var hint = document.createElement("p");
        hint.className = "layman-followup-hint";
        hint.textContent = "复制后可粘贴到：备忘录、就诊时给医生看、或发给家人留存。";
        wrap.appendChild(pre);
        wrap.appendChild(btn);
        wrap.appendChild(hint);
        laymanContent.appendChild(wrap);
        }
        laymanCard.style.display = "";
        laymanCard.removeAttribute("hidden");
      }
    } else {
      if (laymanCard) { laymanCard.style.display = "none"; laymanCard.setAttribute("hidden", ""); }
    }

    if (entry.maskB64 && maskImg) {
      maskImg.src = "data:image/png;base64," + entry.maskB64;
      maskImg.style.display = "";
      if (cardMask) cardMask.classList.add("has-img");
      if (noMaskMsg) noMaskMsg.style.display = "none";
      if (noSegHint) noSegHint.style.display = "none";
    } else {
      if (maskImg) { maskImg.style.display = "none"; maskImg.removeAttribute("src"); }
      if (cardMask) cardMask.classList.remove("has-img");
      if (noMaskMsg) { noMaskMsg.style.display = "flex"; noMaskMsg.textContent = "暂无结果"; }
      if (noSegHint) noSegHint.style.display = "none";
    }

    const probs = entry.report && entry.report.classification && entry.report.classification.probabilities;
    if (probs && Object.keys(probs).length && probBars) {
      probBars.style.display = "flex";
      probBars.innerHTML = "";
      probBars.appendChild(buildProbPie(probs));
      if (cardProb) cardProb.classList.add("has-img");
      if (noProbMsg) noProbMsg.style.display = "none";
    } else {
      if (probBars) { probBars.style.display = "none"; probBars.innerHTML = ""; }
      if (cardProb) cardProb.classList.remove("has-img");
      if (noProbMsg) noProbMsg.style.display = "";
    }

    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderSidebarHistory() {
    const listEl = document.getElementById("sidebarHistoryList");
    const actionsEl = document.getElementById("sidebarHistoryActions");
    const checkAllEl = document.getElementById("sidebarHistoryCheckAll");
    if (!listEl) return;
    const list = getHistory();
    listEl.innerHTML = "";
    if (actionsEl) actionsEl.style.display = list.length ? "flex" : "none";
    if (checkAllEl) checkAllEl.checked = false;
    if (list.length === 0) {
      const empty = document.createElement("p");
      empty.className = "sidebar-history-empty";
      empty.textContent = "暂无旧对话，分析后将在此显示";
      listEl.appendChild(empty);
      return;
    }
    list.forEach(function (entry, i) {
      const label = historyEntryLabel(entry);
      const row = document.createElement("div");
      row.className = "sidebar-history-item-row";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.className = "sidebar-history-item-cb";
      cb.setAttribute("data-index", i);
      cb.addEventListener("click", function (e) { e.stopPropagation(); });
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sidebar-history-item";
      btn.title = (entry.time || "") + " " + label;
      btn.textContent = label;
      btn.addEventListener("click", function (e) {
        if (e.target === cb) return;
        showHistoryEntry(entry);
      });
      row.appendChild(cb);
      row.appendChild(btn);
      listEl.appendChild(row);
    });
  }

  function setupSidebarHistoryBatchDelete() {
    var checkAllEl = document.getElementById("sidebarHistoryCheckAll");
    var btnDel = document.getElementById("sidebarHistoryBtnDelete");
    if (checkAllEl) {
      checkAllEl.addEventListener("change", function () {
        var listEl = document.getElementById("sidebarHistoryList");
        if (!listEl) return;
        listEl.querySelectorAll(".sidebar-history-item-cb").forEach(function (el) { el.checked = checkAllEl.checked; });
      });
    }
    if (btnDel) {
      btnDel.addEventListener("click", function (e) {
        e.preventDefault();
        var list = getHistory();
        var listEl = document.getElementById("sidebarHistoryList");
        if (!listEl || list.length === 0) return;
        var checked = [];
        listEl.querySelectorAll(".sidebar-history-item-cb:checked").forEach(function (el) {
          checked.push(parseInt(el.getAttribute("data-index"), 10));
        });
        if (checked.length === 0) return;
        var set = new Set(checked);
        var next = list.filter(function (_, i) { return !set.has(i); });
        try { localStorage.setItem(HISTORY_KEY, JSON.stringify(next)); } catch (err) {}
        renderSidebarHistory();
        setStatus("已删除 " + checked.length + " 条对话", "success");
      });
    }
  }

  function openHistoryPanel() {
    const list = getHistory();
    const title = "分析历史";
    const body = document.createElement("div");
    body.className = "history-list";
    if (list.length === 0) {
      body.innerHTML = "<p class=\"overlay-text\">暂无历史记录，分析完成后将在此显示。</p>";
    } else {
      var toolbar = document.createElement("div");
      toolbar.className = "history-list-toolbar";
      var clearBtn = document.createElement("button");
      clearBtn.type = "button";
      clearBtn.className = "btn-result";
      clearBtn.textContent = "清空历史";
      clearBtn.addEventListener("click", function () {
        try { localStorage.removeItem(HISTORY_KEY); } catch (e) {}
        setStatus("历史已清空", "success");
        closeOverlay();
        renderSidebarHistory();
        openHistoryPanel();
      });
      var checkAllLabel = document.createElement("label");
      checkAllLabel.className = "history-list-check-all";
      var checkAllCb = document.createElement("input");
      checkAllCb.type = "checkbox";
      checkAllCb.className = "history-list-check-all-cb";
      checkAllLabel.appendChild(checkAllCb);
      checkAllLabel.appendChild(document.createTextNode(" 全选"));
      var btnDel = document.createElement("button");
      btnDel.type = "button";
      btnDel.className = "btn-result history-list-btn-delete";
      btnDel.textContent = "删除选中";
      btnDel.addEventListener("click", function () {
        var listEl = body;
        var checked = [];
        listEl.querySelectorAll(".history-item-cb:checked").forEach(function (el) {
          checked.push(parseInt(el.getAttribute("data-index"), 10));
        });
        if (checked.length === 0) return;
        var set = new Set(checked);
        var next = getHistory().filter(function (_, i) { return !set.has(i); });
        try { localStorage.setItem(HISTORY_KEY, JSON.stringify(next)); } catch (err) {}
        setStatus("已删除 " + checked.length + " 条对话", "success");
        closeOverlay();
        renderSidebarHistory();
        openHistoryPanel();
      });
      toolbar.appendChild(clearBtn);
      toolbar.appendChild(checkAllLabel);
      toolbar.appendChild(btnDel);
      body.appendChild(toolbar);

      var listContainer = document.createElement("div");
      listContainer.className = "history-list-items";
      list.forEach(function (entry, i) {
        const row = document.createElement("div");
        row.className = "history-item-row";
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.className = "history-item-cb";
        cb.setAttribute("data-index", i);
        const item = document.createElement("div");
        item.className = "history-item";
        const label = (entry.time || "") + " · " + historyEntryLabel(entry);
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "history-item-btn";
        btn.innerHTML = escapeHtml(label);
        btn.addEventListener("click", function () {
          reportPre.style.display = reportPre.style.display === "none" ? "block" : "none";
        });
        const reportPre = document.createElement("pre");
        reportPre.className = "history-item-report";
        reportPre.textContent = entry.reportText || "";
        reportPre.style.display = "none";
        item.appendChild(btn);
        item.appendChild(reportPre);
        row.appendChild(cb);
        row.appendChild(item);
        listContainer.appendChild(row);
      });
      checkAllCb.addEventListener("change", function () {
        listContainer.querySelectorAll(".history-item-cb").forEach(function (el) { el.checked = checkAllCb.checked; });
      });
      body.appendChild(listContainer);
    }
    openOverlay(title, body);
  }

  function openSettingsPanel() {
    const raw = localStorage.getItem(SETTINGS_KEY);
    const saved = raw ? (function () { try { return JSON.parse(raw); } catch (e) { return {}; } })() : {};
    const title = "设置";
    const body = document.createElement("div");
    body.className = "settings-form";
    body.innerHTML =
      "<label class=\"settings-row\"><span>默认勾选「病灶分割」</span><input type=\"checkbox\" id=\"settingDoSeg\" " + (saved.doSeg !== false ? "checked" : "") + " /></label>" +
      "<label class=\"settings-row\"><span>默认勾选「病变分类」</span><input type=\"checkbox\" id=\"settingDoClf\" " + (saved.doClf !== false ? "checked" : "") + " /></label>" +
      "<label class=\"settings-row\"><span>置信度阈值</span><input type=\"number\" id=\"settingThreshold\" min=\"0\" max=\"1\" step=\"0.1\" value=\"" + (saved.threshold != null ? saved.threshold : "0.6") + "\" /></label>" +
      "<button type=\"button\" class=\"btn-result btn-save\" id=\"settingSave\">保存设置</button>";
    body.querySelector("#settingSave").addEventListener("click", function () {
      const thresholdEl = document.getElementById("settingThreshold");
      const seg = document.getElementById("settingDoSeg").checked;
      const clf = document.getElementById("settingDoClf").checked;
      const threshold = thresholdEl ? parseFloat(thresholdEl.value) || 0.6 : 0.6;
      const obj = { doSeg: seg, doClf: clf, threshold };
      try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(obj)); } catch (e) {}
      doSegEl.checked = seg;
      doClfEl.checked = clf;
      if (document.getElementById("threshold")) document.getElementById("threshold").value = threshold;
      setStatus("设置已保存", "success");
      closeOverlay();
    });
    openOverlay(title, body);
  }

  function loadSettings() {
    try {
      const raw = localStorage.getItem(SETTINGS_KEY);
      if (!raw) return;
      const s = JSON.parse(raw);
      if (s.doSeg !== undefined) doSegEl.checked = s.doSeg;
      if (s.doClf !== undefined) doClfEl.checked = s.doClf;
      if (s.threshold != null) {
        const th = document.getElementById("threshold");
        if (th) th.value = s.threshold;
      }
    } catch (e) {}
  }
  loadSettings();

  var loadingOverlay = document.getElementById("loadingOverlay");
  var loadingText = document.getElementById("loadingText");
  var resultError = document.getElementById("resultError");

  async function runAnalyze() {
    if (!currentFiles.length) return;
    analyzeBtn.disabled = true;
    if (resultError) { resultError.style.display = "none"; resultError.textContent = ""; }
    if (loadingOverlay) { loadingOverlay.hidden = false; if (loadingText) loadingText.textContent = "分析中…"; }
    const doSeg = doSegEl.checked;
    const doClf = doClfEl.checked;
    const threshold = document.getElementById("threshold").value;
    const url = `${API_BASE}/api/analyze?do_seg=${doSeg}&do_clf=${doClf}&uncertainty_threshold=${encodeURIComponent(threshold)}`;

    try {
      if (currentFiles.length === 1) {
        setStatus("分析中…", "");
        const form = new FormData();
        form.append("file", currentFiles[0]);
        const res = await fetch(url, { method: "POST", body: form });
        if (!res.ok) {
          const err = await res.json().catch(() => ({ detail: res.statusText }));
          throw new Error(err.detail || res.statusText);
        }
        const data = await res.json();
        showResults(data, currentFiles[0], { doSeg: doSeg, doClf: doClf });
        setStatus("分析完成", "success");
      } else {
        if (loadingText) loadingText.textContent = "正在分析 " + currentFiles.length + " 张图片…";
        setStatus("正在分析 " + currentFiles.length + " 张图片…", "");
        const results = [];
        for (let i = 0; i < currentFiles.length; i++) {
          if (loadingText) loadingText.textContent = "正在分析 " + (i + 1) + "/" + currentFiles.length + "…";
          setStatus("正在分析 " + (i + 1) + "/" + currentFiles.length + "…", "");
          const form = new FormData();
          form.append("file", currentFiles[i]);
          const res = await fetch(url, { method: "POST", body: form });
          if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: res.statusText }));
            results.push({ file: currentFiles[i], error: err.detail || res.statusText });
          } else {
            const data = await res.json();
            results.push({ file: currentFiles[i], data });
          }
        }
        showResults(results, null, { doSeg: doSeg, doClf: doClf });
        setStatus("分析完成，共 " + currentFiles.length + " 张", "success");
      }
    } catch (e) {
      setStatus("错误: " + e.message, "error");
      welcomeSection.hidden = true;
      resultsSection.hidden = false;
      if (document.getElementById("singleResultWrap")) document.getElementById("singleResultWrap").style.display = "none";
      if (document.getElementById("multiResultContainer")) document.getElementById("multiResultContainer").style.display = "none";
      if (resultError) { resultError.style.display = "block"; resultError.textContent = "分析失败: " + e.message; }
      resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
    } finally {
      analyzeBtn.disabled = false;
      if (loadingOverlay) loadingOverlay.hidden = true;
    }
  }

  function buildProbPie(probs) {
    if (!probs || !Object.keys(probs).length) return null;
    const palette = ["#6366f1", "#22c55e", "#eab308", "#ef4444", "#8b5cf6", "#06b6d4", "#f97316"];
    const entries = Object.entries(probs).sort((a, b) => b[1] - a[1]);
    let acc = 0;
    const gradientParts = entries.map(function (entry, i) {
      const pct = entry[1] * 100;
      const start = acc;
      acc += pct;
      return palette[i % palette.length] + " " + start + "% " + acc + "%";
    });
    const wrap = document.createElement("div");
    wrap.className = "prob-bars";
    wrap.style.display = "flex";
    const pie = document.createElement("div");
    pie.className = "prob-pie";
    pie.style.background = "conic-gradient(" + gradientParts.join(", ") + ")";
    wrap.appendChild(pie);
    const legend = document.createElement("div");
    legend.className = "prob-pie-legend";
    entries.forEach(function (entry, i) {
      const pct = (entry[1] * 100).toFixed(1);
      const item = document.createElement("div");
      item.className = "prob-pie-legend-item";
      item.innerHTML = "<span class=\"prob-pie-dot\" style=\"background:" + palette[i % palette.length] + "\"></span><span class=\"prob-pie-name\">" + entry[0] + "</span><span class=\"prob-pie-pct\">" + pct + "%</span>";
      legend.appendChild(item);
    });
    wrap.appendChild(legend);
    return wrap;
  }

  function renderMultiResultByDisease(list) {
    const container = document.getElementById("multiResultByDiseaseContent");
    if (!container) return;
    container.innerHTML = "";
    const groups = {};
    list.forEach(function (item, idx) {
      if (item.error) return;
      const c = item.data.report && item.data.report.classification;
      const name = c && c.class_name ? c.class_name : "other";
      if (!groups[name]) groups[name] = [];
      groups[name].push({ item, idx });
    });
    const order = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc", "other"];
    order.forEach(function (name) {
      if (!groups[name] || !groups[name].length) return;
      const groupDiv = document.createElement("div");
      groupDiv.className = "multi-result-by-disease-group";
      const title = document.createElement("div");
      title.className = "multi-result-by-disease-group-title";
      title.textContent = name === "other" ? "其他" : name + "（" + groups[name].length + "）";
      groupDiv.appendChild(title);
      const itemsWrap = document.createElement("div");
      itemsWrap.className = "multi-result-by-disease-group-items";
      groups[name].forEach(function (_ref) {
        const item = _ref.item;
        const idx = _ref.idx;
        const card = document.createElement("div");
        card.className = "multi-result-item";
        card.setAttribute("data-index", idx);
        const report = item.data.report || {};
        const c = report.classification || {};
        const fileName = item.file ? item.file.name : "image" + (idx + 1);
        const txt = (c.class_name || "N/A") + " " + (c.confidence != null ? (c.confidence * 100).toFixed(1) + "%" : "");
        const thumbUrl = item.file ? URL.createObjectURL(item.file) : "";
        const thumbHtml = thumbUrl ? "<img src=\"" + thumbUrl + "\" alt=\"\" />" : "<span>图" + (idx + 1) + "</span>";
        card.innerHTML = "<div class=\"multi-result-thumb\">" + thumbHtml + "</div><div class=\"multi-result-info\"><strong>" + escapeHtml(fileName) + "</strong><p class=\"multi-result-class\">" + escapeHtml(txt) + "</p><div class=\"multi-result-pie\"></div></div>";
        const pieEl = card.querySelector(".multi-result-pie");
        if (report.classification && report.classification.probabilities) {
          const pie = buildProbPie(report.classification.probabilities);
          if (pie) pieEl.appendChild(pie);
        }
        card.addEventListener("click", function () { showMultiItemDetail(idx); });
        itemsWrap.appendChild(card);
      });
      groupDiv.appendChild(itemsWrap);
      container.appendChild(groupDiv);
    });
  }

  function renderBatchPreviewStrip(selectedIdx) {
    var singlePreview = document.getElementById("singlePreview");
    var previewStrip = document.getElementById("previewStrip");
    if (!previewStrip || !singlePreview || !lastAnalyzeResults.length) return;
    previewStripUrls.forEach(function (u) { URL.revokeObjectURL(u); });
    previewStripUrls = [];
    previewStrip.innerHTML = "";
    lastAnalyzeResults.forEach(function (item, i) {
      var wrap = document.createElement("div");
      wrap.className = "preview-strip-item" + (i === selectedIdx ? " preview-strip-item--current" : "");
      wrap.setAttribute("data-index", i);
      wrap.title = item.file ? item.file.name : "图" + (i + 1);
      var url = item.file ? URL.createObjectURL(item.file) : "";
      previewStripUrls.push(url);
      if (url) {
        var img = document.createElement("img");
        img.src = url;
        img.alt = item.file ? item.file.name : "";
        wrap.appendChild(img);
      } else {
        wrap.appendChild(document.createTextNode("图" + (i + 1)));
      }
      wrap.addEventListener("click", function () { showMultiItemDetail(i); });
      previewStrip.appendChild(wrap);
    });
    singlePreview.style.display = "none";
    previewStrip.style.display = "flex";
  }

  function showMultiItemDetail(idx) {
    if (!lastAnalyzeResults.length || idx < 0 || idx >= lastAnalyzeResults.length) return;
    viewingMultiDetailIndex = idx;
    const item = lastAnalyzeResults[idx];
    const data = item.data;
    const file = item.file;
    const report = data.report || {};
    const singleWrap = document.getElementById("singleResultWrap");
    const multiContainer = document.getElementById("multiResultContainer");
    const byDiseaseEl = document.getElementById("multiResultByDisease");
    if (singleWrap) singleWrap.style.display = "block";
    if (multiContainer) multiContainer.style.display = "none";
    if (byDiseaseEl) byDiseaseEl.style.display = "none";
    var btnBackToListEl = document.getElementById("btnBackToList");
    if (btnBackToListEl) btnBackToListEl.style.display = "inline-block";

    lastReportText = formatReportText(report);
    lastFileName = file ? file.name : "image";
    lastReportForChat = report;
    reportText.textContent = lastReportText;

    renderBatchPreviewStrip(idx);
    var previewEl = document.getElementById("preview");
    if (previewEl) previewEl.removeAttribute("src");

    var laymanCard = document.getElementById("laymanCard");
    var laymanContent = document.getElementById("laymanContent");
    if (laymanCard && laymanContent && (report.layman_description || report.layman_suggestions)) {
      laymanContent.innerHTML = "";
      if (report.layman_description) {
        var p = document.createElement("p");
        p.className = "layman-desc";
        p.innerHTML = escapeHtml(report.layman_description).replace(/\n/g, "<br>");
        laymanContent.appendChild(p);
      }
      if (report.layman_suggestions) {
        var p2 = document.createElement("p");
        p2.className = "layman-sugg";
        p2.innerHTML = "建议：<br>" + escapeHtml(report.layman_suggestions).replace(/\n/g, "<br>");
        laymanContent.appendChild(p2);
      }
      if (report.layman_followup) {
        var wrap = document.createElement("div");
        wrap.className = "layman-followup";
        wrap.innerHTML = "<span class=\"layman-followup-title\">支持继续提问：您可向医生咨询以下问题（可复制携带就诊）</span>";
        var pre = document.createElement("pre");
        pre.className = "layman-followup-text";
        pre.textContent = report.layman_followup;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn-result layman-followup-copy";
        btn.textContent = "复制问题";
        btn.addEventListener("click", function () {
          navigator.clipboard.writeText(report.layman_followup).then(function () { setStatus("已复制到剪贴板", "success"); }).catch(function () { setStatus("复制失败", "error"); });
        });
        var hint = document.createElement("p");
        hint.className = "layman-followup-hint";
        hint.textContent = "复制后可粘贴到：备忘录、就诊时给医生看、或发给家人留存。";
        wrap.appendChild(pre);
        wrap.appendChild(btn);
        wrap.appendChild(hint);
        laymanContent.appendChild(wrap);
      }
      laymanCard.style.display = "";
      laymanCard.removeAttribute("hidden");
    } else if (laymanCard) { laymanCard.style.display = "none"; laymanCard.setAttribute("hidden", ""); }

    var maskImg = document.getElementById("maskImg");
    var noMaskMsg = document.getElementById("noMaskMsg");
    var noSegHint = document.getElementById("noSegHint");
    var cardMask = document.getElementById("cardMask");
    if (data.mask_b64 && maskImg) {
      maskImg.src = "data:image/png;base64," + data.mask_b64;
      maskImg.style.display = "";
      if (cardMask) cardMask.classList.add("has-img");
      if (noMaskMsg) noMaskMsg.style.display = "none";
      if (noSegHint) noSegHint.style.display = "none";
    } else {
      if (maskImg) { maskImg.style.display = "none"; maskImg.removeAttribute("src"); }
      if (cardMask) cardMask.classList.remove("has-img");
      if (noMaskMsg) noMaskMsg.style.display = "flex";
      if (noSegHint) noSegHint.style.display = "none";
    }

    var probBars = document.getElementById("probBars");
    var noProbMsg = document.getElementById("noProbMsg");
    var cardProb = document.getElementById("cardProb");
    var probs = report.classification && report.classification.probabilities;
    if (probs && Object.keys(probs).length && probBars) {
      probBars.style.display = "flex";
      probBars.innerHTML = "";
      probBars.appendChild(buildProbPie(probs));
      if (cardProb) cardProb.classList.add("has-img");
      if (noProbMsg) noProbMsg.style.display = "none";
    } else {
      if (probBars) { probBars.style.display = "none"; probBars.innerHTML = ""; }
      if (cardProb) cardProb.classList.remove("has-img");
      if (noProbMsg) noProbMsg.style.display = "";
    }
    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function showMultiList() {
    viewingMultiDetailIndex = null;
    lastReportForChat = null;
    var singleWrap = document.getElementById("singleResultWrap");
    var multiContainer = document.getElementById("multiResultContainer");
    var byDiseaseEl = document.getElementById("multiResultByDisease");
    var btnBackToListEl = document.getElementById("btnBackToList");
    renderBatchPreviewStrip(-1);
    if (singleWrap) singleWrap.style.display = "none";
    if (multiContainer) multiContainer.style.display = "block";
    if (byDiseaseEl) byDiseaseEl.style.display = "block";
    if (btnBackToListEl) btnBackToListEl.style.display = "none";
    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function showResults(dataOrList, singleFile, options) {
    options = options || {};
    const didRequestSeg = options.doSeg === true;
    if (resultError) { resultError.style.display = "none"; resultError.textContent = ""; }
    welcomeSection.hidden = true;
    resultsSection.hidden = false;

    const singleWrap = document.getElementById("singleResultWrap");
    const multiContainer = document.getElementById("multiResultContainer");

    if (Array.isArray(dataOrList)) {
      viewingMultiDetailIndex = null;
      lastReportForChat = null;
      if (singleWrap) singleWrap.style.display = "none";
      var laymanCardMulti = document.getElementById("laymanCard");
      if (laymanCardMulti) { laymanCardMulti.style.display = "none"; }
      var btnBackToListEl = document.getElementById("btnBackToList");
      if (btnBackToListEl) btnBackToListEl.style.display = "none";
      if (multiContainer) {
        multiContainer.style.display = "block";
        multiContainer.innerHTML = "";
        lastAnalyzeResults = dataOrList;
        renderBatchPreviewStrip(-1);
        const reportLines = ["========== 批量分析报告 =========="];
        dataOrList.forEach(function (item, idx) {
          const name = item.file ? item.file.name : "image" + (idx + 1);
          const card = document.createElement("div");
          card.className = "multi-result-item";
          card.setAttribute("data-index", idx);
          if (item.error) {
            card.innerHTML = "<div class=\"multi-result-thumb\" style=\"background:var(--bg)\"><span>失败</span></div><div class=\"multi-result-info\"><strong>" + escapeHtml(name) + "</strong><p class=\"multi-result-error\">" + escapeHtml(item.error) + "</p></div>";
          } else {
            const report = item.data.report || {};
            const c = report.classification || {};
            const txt = (c.class_name || "N/A") + " " + (c.confidence != null ? (c.confidence * 100).toFixed(1) + "%" : "");
            if (report.classification) reportLines.push("\n--- " + name + " ---\n" + formatReportText(report).replace(/^==========[^=]+==========\n/, ""));
            const thumbUrl = item.file ? URL.createObjectURL(item.file) : "";
            const thumbHtml = thumbUrl ? "<img src=\"" + thumbUrl + "\" alt=\"\" />" : "<span>图" + (idx + 1) + "</span>";
            card.innerHTML = "<div class=\"multi-result-thumb\">" + thumbHtml + "</div><div class=\"multi-result-info\"><strong>" + escapeHtml(name) + "</strong><p class=\"multi-result-class\">" + escapeHtml(txt) + "</p><div class=\"multi-result-pie\"></div></div>";
            const pieEl = card.querySelector(".multi-result-pie");
            if (report.classification && report.classification.probabilities) {
              const pie = buildProbPie(report.classification.probabilities);
              if (pie) pieEl.appendChild(pie);
            }
          }
          card.addEventListener("click", function () { showMultiItemDetail(idx); });
          multiContainer.appendChild(card);
        });
        lastReportText = reportLines.join("\n");
        lastFileName = "batch";
        lastAnalyzeResult = dataOrList;
        renderMultiResultByDisease(dataOrList);
        (function pushBatchHistory() {
          var list = [];
          dataOrList.forEach(function (item) {
            if (!item.data || !item.data.report) return;
            var r = item.data.report;
            list.push({
              entry: {
                time: new Date().toLocaleString("zh-CN"),
                fileName: item.file ? item.file.name : "",
                reportText: formatReportText(r),
                className: (r.classification && r.classification.class_name) ? r.classification.class_name : "",
                report: r,
                maskB64: item.data.mask_b64 || null,
                probMapB64: item.data.prob_map_b64 || null,
                batchSize: dataOrList.length
              },
              file: item.file
            });
          });
          var promises = list.map(function (x) { return x.file ? createThumbnail(x.file) : Promise.resolve(""); });
          Promise.all(promises).then(function (thumbs) {
            thumbs.forEach(function (thumb, i) {
              if (list[i]) {
                list[i].entry.imageDataUrl = thumb || null;
                pushHistory(list[i].entry);
              }
            });
          });
        })();
      }
      var byDiseaseEl = document.getElementById("multiResultByDisease");
      if (byDiseaseEl) byDiseaseEl.style.display = "block";
    } else {
      const data = dataOrList;
      const file = singleFile || (currentFiles && currentFiles[0]);
      if (singleWrap) singleWrap.style.display = "block";
      if (multiContainer) multiContainer.style.display = "none";
      var byDiseaseHide = document.getElementById("multiResultByDisease");
      if (byDiseaseHide) byDiseaseHide.style.display = "none";

      const report = data.report || {};
      lastReportText = formatReportText(report);
      lastAnalyzeResult = data;
      lastReportForChat = report;
      lastFileName = file ? file.name : "image";
      (function saveHistoryWithMedia() {
        var entry = {
          time: new Date().toLocaleString("zh-CN"),
          fileName: lastFileName,
          reportText: lastReportText,
          className: (report.classification && report.classification.class_name) ? report.classification.class_name : "",
          report: report,
          maskB64: data.mask_b64 || null,
          probMapB64: data.prob_map_b64 || null
        };
        if (file) {
          createThumbnail(file).then(function (thumb) {
            entry.imageDataUrl = thumb || null;
            pushHistory(entry);
          });
        } else {
          pushHistory(entry);
        }
      })();

      reportText.textContent = lastReportText;

      const laymanCard = document.getElementById("laymanCard");
      const laymanContent = document.getElementById("laymanContent");
      if (laymanCard && laymanContent) {
        const desc = report.layman_description;
        const sugg = report.layman_suggestions;
        const followup = report.layman_followup;
        if (desc || sugg) {
          laymanContent.innerHTML = "";
          if (desc) {
            const p = document.createElement("p");
            p.className = "layman-desc";
            p.innerHTML = escapeHtml(desc).replace(/\n/g, "<br>");
            laymanContent.appendChild(p);
          }
          if (sugg) {
            const p = document.createElement("p");
            p.className = "layman-sugg";
            p.innerHTML = "建议：<br>" + escapeHtml(sugg).replace(/\n/g, "<br>");
            laymanContent.appendChild(p);
          }
          if (followup) {
            const wrap = document.createElement("div");
            wrap.className = "layman-followup";
            wrap.innerHTML = "<span class=\"layman-followup-title\">支持继续提问：您可向医生咨询以下问题（可复制携带就诊）</span>";
            const pre = document.createElement("pre");
            pre.className = "layman-followup-text";
            pre.textContent = followup;
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "btn-result layman-followup-copy";
            btn.textContent = "复制问题";
            btn.addEventListener("click", function () {
              navigator.clipboard.writeText(followup).then(function () { setStatus("已复制到剪贴板", "success"); }).catch(function () { setStatus("复制失败", "error"); });
            });
            const hint = document.createElement("p");
            hint.className = "layman-followup-hint";
            hint.textContent = "复制后可粘贴到：备忘录、就诊时给医生看、或发给家人留存。";
            wrap.appendChild(pre);
            wrap.appendChild(btn);
            wrap.appendChild(hint);
            laymanContent.appendChild(wrap);
          }
          laymanCard.style.display = "";
          laymanCard.removeAttribute("hidden");
        } else {
          laymanCard.style.display = "none";
          laymanContent.innerHTML = "";
        }
      }

      const noMaskMsg = document.getElementById("noMaskMsg");
      const noSegHint = document.getElementById("noSegHint");
      const noProbMsg = document.getElementById("noProbMsg");
      const probBars = document.getElementById("probBars");

      if (data.mask_b64) {
        maskImg.src = "data:image/png;base64," + data.mask_b64;
        maskImg.style.display = "";
        if (noMaskMsg) noMaskMsg.style.display = "none";
        if (noSegHint) noSegHint.style.display = "none";
        if (cardMask) cardMask.classList.add("has-img");
      } else {
        maskImg.style.display = "none";
        maskImg.removeAttribute("src");
        if (cardMask) cardMask.classList.remove("has-img");
        if (noMaskMsg) noMaskMsg.style.display = "none";
        if (noSegHint) {
          noSegHint.style.display = "flex";
          noSegHint.textContent = didRequestSeg
            ? "未返回分割结果（可能未加载分割模型 unet.pt）"
            : "未勾选病灶分割";
        }
      }

      probImg.style.display = "none";
      probImg.removeAttribute("src");
      const probs = report.classification && report.classification.probabilities;
      if (probs && Object.keys(probs).length) {
        if (noProbMsg) noProbMsg.style.display = "none";
        if (probBars) {
          probBars.style.display = "flex";
          probBars.innerHTML = "";
          probBars.appendChild(buildProbPie(probs));
          cardProb && cardProb.classList.add("has-img");
        }
      } else {
        if (noProbMsg) noProbMsg.style.display = "";
        if (probBars) probBars.style.display = "none";
        if (cardProb) cardProb.classList.remove("has-img");
      }
    }

    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function escapeHtml(s) {
    const div = document.createElement("div");
    div.textContent = s;
    return div.innerHTML;
  }

  function downloadBlob(blob, filename) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  if (btnSaveResult) {
    btnSaveResult.addEventListener("click", function () {
      if (!lastReportText) return;
      const ts = new Date().toISOString().slice(0, 19).replace(/[-:T]/g, "");
      const base = "分析报告_" + ts + "_" + (lastFileName.replace(/\.[^.]+$/, "") || "image");
      const txtBlob = new Blob([lastReportText], { type: "text/plain;charset=utf-8" });
      downloadBlob(txtBlob, base + ".txt");
      if (lastAnalyzeResult) {
        const jsonBlob = new Blob([JSON.stringify(lastAnalyzeResult, null, 2)], { type: "application/json;charset=utf-8" });
        downloadBlob(jsonBlob, base + ".json");
      }
      setStatus("已保存分析结果（.txt + .json）", "success");
    });
  }

  if (btnContinueAnalyze) {
    btnContinueAnalyze.addEventListener("click", function (e) {
      e.preventDefault();
      resetConversation();
      setStatus("可继续上传下一张图片进行分析");
      if (welcomeSection) welcomeSection.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  if (btnBackToList) {
    btnBackToList.addEventListener("click", function (e) {
      e.preventDefault();
      showMultiList();
    });
  }

  var chatMessages = document.getElementById("chatMessages");
  var chatInput = document.getElementById("chatInput");
  var chatSend = document.getElementById("chatSend");
  function appendChatMessage(role, text) {
    if (!chatMessages) return;
    var div = document.createElement("div");
    div.className = "chat-msg chat-msg-" + role;
    if (role === "user") {
      div.innerHTML = "<strong>我</strong>" + escapeHtml(text);
    } else {
      div.textContent = text;
    }
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }
  async function sendChatMessage() {
    if (!chatInput || !chatSend) return;
    var msg = (chatInput.value || "").trim();
    if (!msg) return;
    chatInput.value = "";
    appendChatMessage("user", msg);
    chatSend.disabled = true;
    setStatus("大模型思考中…", "");
    try {
      var res = await fetch(API_BASE + "/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg, report: lastReportForChat })
      });
      var data = await res.json().catch(function () { return {}; });
      if (!res.ok) {
        var errMsg = Array.isArray(data.detail) ? (data.detail[0] && data.detail[0].msg) || data.detail[0] : data.detail;
        throw new Error(typeof errMsg === "string" ? errMsg : res.statusText || "请求失败");
      }
      appendChatMessage("assistant", data.reply || "（无回复）");
      setStatus("", "");
    } catch (e) {
      appendChatMessage("assistant", "错误：" + (e.message || "无法连接大模型，请确认已配置讯飞星火 API。"));
      setStatus("对话失败: " + e.message, "error");
    }
    chatSend.disabled = false;
  }
  if (chatSend) chatSend.addEventListener("click", sendChatMessage);
  if (chatInput) {
    chatInput.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendChatMessage();
      }
    });
  }

  function formatReportText(report) {
    const lines = ["========== 医学图像分析报告 =========="];
    if (report.classification) {
      const c = report.classification;
      lines.push("诊断类别: " + (c.class_name || "N/A"));
      lines.push("置信度: " + (c.confidence != null ? (c.confidence * 100).toFixed(1) + "%" : "N/A"));
      if (c.probabilities) {
        lines.push("各类别概率:");
        Object.entries(c.probabilities)
          .sort(function (a, b) { return b[1] - a[1]; })
          .forEach(function (entry) {
            lines.push("  " + entry[0] + ": " + (entry[1] * 100).toFixed(1) + "%");
          });
      }
    }
    if (report.segmentation) {
      const s = report.segmentation;
      lines.push("病灶区域占比: " + (s.lesion_area_ratio != null ? (s.lesion_area_ratio * 100).toFixed(2) + "%" : "N/A"));
      if (s.fallback) lines.push("分割说明: 当前为简单阈值分割（可放置 checkpoints/unet.pt 以使用模型分割）");
    }
    lines.push("决策: " + (report.decision || "N/A"));
    lines.push("需人工复核: " + (report.need_review ? "是" : "否"));
    if (report.summary) lines.push(report.summary);
    if (report.layman_description || report.layman_suggestions) {
      lines.push("");
      lines.push("通俗说明与建议见下方「结果说明与建议」卡片。");
    }
    return lines.join("\n");
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (overlay) overlay.setAttribute("hidden", "");
    if (atDropdownWrap) atDropdownWrap.style.display = "none";
    if (tipsPopover) tipsPopover.style.display = "none";
    renderSidebarHistory();
    setupSidebarHistoryBatchDelete();
  });
})();
