// 更新后的前端JavaScript
document.addEventListener("DOMContentLoaded", function () {
  // 文本输入方式切换
  const textTypeFile = document.getElementById("text_type_file");
  const textTypeDirect = document.getElementById("text_type_direct");
  const textFileGroup = document.getElementById("text-file-group");
  const textInputGroup = document.getElementById("text-input-group");
  const textFileInput = document.getElementById("text_file");
  const textContentInput = document.getElementById("text_content");

  function toggleTextInput() {
    if (textTypeFile.checked) {
      textFileGroup.style.display = "block";
      textInputGroup.style.display = "none";
      textFileInput.setAttribute("required", "required");
      textContentInput.removeAttribute("required");
    } else {
      textFileGroup.style.display = "none";
      textInputGroup.style.display = "block";
      textFileInput.removeAttribute("required");
      textContentInput.setAttribute("required", "required");
    }
  }

  textTypeFile.addEventListener("change", toggleTextInput);
  textTypeDirect.addEventListener("change", toggleTextInput);

  // 初始化
  toggleTextInput();

  // 分析按钮点击事件
  const analyzeBtn = document.getElementById("analyze-btn");
  analyzeBtn.addEventListener("click", analyzeContent);

  // 聊天发送按钮
  const sendChatBtn = document.getElementById("send-chat-btn");
  sendChatBtn.addEventListener("click", sendChatMessage);

  // 清空对话按钮
  const clearChatBtn = document.getElementById("clear-chat-btn");
  clearChatBtn.addEventListener("click", clearChat);

  // 加载对话历史
  loadConversationHistory();
});

// 分析内容
function analyzeContent() {
  const form = document.getElementById("analysis-form");
  const formData = new FormData(form);
  const analysisType = document.getElementById("analysis_type").value;

  // 验证必填字段
  const imageFile = document.getElementById("image_file").files[0];
  if (!imageFile) {
    alert("请上传图像文件");
    return;
  }

  if (document.getElementById("text_type_file").checked) {
    const textFile = document.getElementById("text_file").files[0];
    if (!textFile) {
      alert("请上传文本文件");
      return;
    }
  } else {
    const textContent = document.getElementById("text_content").value;
    if (!textContent.trim()) {
      alert("请输入文本内容");
      return;
    }
  }

  // 显示加载状态
  const analyzeBtn = document.getElementById("analyze-btn");
  const originalText = analyzeBtn.textContent;
  analyzeBtn.innerHTML = '<span class="loading"></span> 分析中...';
  analyzeBtn.disabled = true;

  // 隐藏所有结果容器
  document.getElementById("basic-result").style.display = "none";
  document.getElementById("vad-result").style.display = "none";
  document.getElementById("intensity-result").style.display = "none";

  // 发送请求
  fetch("/analyze", {
    method: "POST",
    body: formData,
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error("网络响应不正常");
      }
      return response.json();
    })
    .then((data) => {
      if (data.error) {
        throw new Error(data.error);
      }

      // 根据分析类型显示结果
      if (data.type === "vad") {
        displayVADResult(data);
      } else if (data.type === "intensity") {
        displayIntensityResult(data);
      } else {
        displayBasicResult(data);
      }
    })
    .catch((error) => {
      console.error("Error:", error);
      alert("分析失败: " + error.message);
    })
    .finally(() => {
      // 恢复按钮状态
      const analyzeBtn = document.getElementById("analyze-btn");
      analyzeBtn.textContent = "分析情感";
      analyzeBtn.disabled = false;
    });
}

// 显示基础情感分析结果
function displayBasicResult(data) {
  const resultContainer = document.getElementById("basic-result");
  document.getElementById("sentiment-result").textContent =
    data.sentiment || "未知";
  document.getElementById("confidence-result").textContent =
    (data.confidence * 100).toFixed(1) + "%";
  document.getElementById("factors-result").textContent =
    data.factors || "未知";

  // 设置情感颜色
  const sentimentElement = document.getElementById("sentiment-result");
  if (data.sentiment === "正面") {
    sentimentElement.style.color = "#10B981";
  } else if (data.sentiment === "负面") {
    sentimentElement.style.color = "#EF4444";
  } else {
    sentimentElement.style.color = "#6B7280";
  }

  resultContainer.style.display = "block";
}

// 显示三维情感空间分析结果
function displayVADResult(data) {
  const resultContainer = document.getElementById("vad-result");

  // 更新数值显示
  document.getElementById("valence-value").textContent = data.valence;
  document.getElementById("arousal-value").textContent = data.arousal;
  document.getElementById("dominance-value").textContent = data.dominance;

  // 创建或更新雷达图
  const ctx = document.getElementById("vad-radar-chart").getContext("2d");

  if (window.vadChart) {
    window.vadChart.destroy();
  }

  window.vadChart = new Chart(ctx, {
    type: "radar",
    data: {
      labels: ["愉悦度", "唤醒度", "主导度"],
      datasets: [
        {
          label: "情感空间分析",
          data: [data.valence, data.arousal, data.dominance],
          backgroundColor: "rgba(90, 63, 255, 0.2)",
          borderColor: "rgba(90, 63, 255, 1)",
          pointBackgroundColor: "rgba(90, 63, 255, 1)",
          pointBorderColor: "#fff",
          pointHoverBackgroundColor: "#fff",
          pointHoverBorderColor: "rgba(90, 63, 255, 1)",
        },
      ],
    },
    options: {
      scales: {
        r: {
          angleLines: {
            display: true,
          },
          suggestedMin: -100,
          suggestedMax: 100,
          ticks: {
            stepSize: 50,
          },
        },
      },
    },
  });

  resultContainer.style.display = "block";
}

// 显示情感强度与置信度分析结果
function displayIntensityResult(data) {
  const resultContainer = document.getElementById("intensity-result");

  // 更新数值显示
  document.getElementById("label-value").textContent = data.label;
  document.getElementById("intensity-value").textContent =
    data.intensity.toFixed(2);
  document.getElementById("confidence-value").textContent =
    data.confidence.toFixed(2);

  // 更新进度条
  document.getElementById("intensity-fill").style.width =
    data.intensity * 100 + "%";
  document.getElementById("confidence-fill").style.width =
    data.confidence * 100 + "%";

  // 设置标签颜色和文本
  const labelElement = document.getElementById("label-value");
  if (data.label === "positive") {
    labelElement.textContent = "正面";
    labelElement.style.color = "#10B981";
  } else if (data.label === "negative") {
    labelElement.textContent = "负面";
    labelElement.style.color = "#EF4444";
  } else {
    labelElement.textContent = "中性";
    labelElement.style.color = "#6B7280";
  }

  resultContainer.style.display = "block";
}

// 多轮对话功能
function sendChatMessage() {
  const messageInput = document.getElementById("chat-input-text");
  const imageInput = document.getElementById("chat-input-image");
  const message = messageInput.value.trim();

  if (!message && !imageInput.files[0]) {
    alert("请输入消息或选择图片");
    return;
  }

  // 添加用户消息到聊天界面
  addMessageToChat("user", message, imageInput.files[0]);

  // 准备表单数据
  const formData = new FormData();
  formData.append("message", message);

  if (imageInput.files[0]) {
    formData.append("image_file", imageInput.files[0]);
  }

  // 显示加载状态
  const sendBtn = document.getElementById("send-chat-btn");
  const originalText = sendBtn.textContent;
  sendBtn.innerHTML = '<span class="loading"></span> 发送中...';
  sendBtn.disabled = true;

  // 发送请求
  fetch("/multiturn", {
    method: "POST",
    body: formData,
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error("网络响应不正常");
      }
      return response.json();
    })
    .then((data) => {
      if (data.error) {
        throw new Error(data.error);
      }

      // 添加助手响应到聊天界面
      addMessageToChat("assistant", data.response);

      // 清空输入框
      messageInput.value = "";
      imageInput.value = "";
    })
    .catch((error) => {
      console.error("Error:", error);
      alert("发送消息失败: " + error.message);
    })
    .finally(() => {
      // 恢复按钮状态
      sendBtn.textContent = originalText;
      sendBtn.disabled = false;
    });
}

// 添加消息到聊天界面
function addMessageToChat(role, content, imageFile = null) {
  const chatMessages = document.getElementById("chat-messages");
  const messageDiv = document.createElement("div");
  messageDiv.className = `message ${role}`;

  let messageContent = "";
  if (imageFile) {
    const imageUrl = URL.createObjectURL(imageFile);
    messageContent += `<img src="${imageUrl}" alt="上传图片" style="max-width: 200px; margin-bottom: 8px;"><br>`;
  }

  if (content) {
    messageContent += content;
  }

  messageDiv.innerHTML = `
        <div class="message-content">
            ${messageContent}
        </div>
    `;

  chatMessages.appendChild(messageDiv);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

// 加载对话历史
function loadConversationHistory() {
  fetch("/conversation_history")
    .then((response) => {
      if (!response.ok) {
        throw new Error("网络响应不正常");
      }
      return response.json();
    })
    .then((data) => {
      const chatMessages = document.getElementById("chat-messages");

      // 清空现有消息（保留欢迎消息）
      while (chatMessages.children.length > 1) {
        chatMessages.removeChild(chatMessages.lastChild);
      }

      // 添加历史消息
      data.messages.forEach((msg) => {
        // 这里简化处理，实际应该区分图像和文本
        addMessageToChat(msg.role, msg.content);
      });
    })
    .catch((error) => {
      console.error("Error loading conversation history:", error);
    });
}

// 清空对话
function clearChat() {
  if (confirm("确定要清空对话历史吗？")) {
    fetch("/clear_conversation", {
      method: "POST",
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error("网络响应不正常");
        }
        return response.json();
      })
      .then((data) => {
        if (data.status === "success") {
          const chatMessages = document.getElementById("chat-messages");

          // 清空所有消息（保留欢迎消息）
          while (chatMessages.children.length > 1) {
            chatMessages.removeChild(chatMessages.lastChild);
          }
        }
      })
      .catch((error) => {
        console.error("Error clearing conversation:", error);
        alert("清空对话失败: " + error.message);
      });
  }
}
