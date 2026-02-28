from appium import webdriver
from appium.options.common.base import AppiumOptions
from appium.webdriver.common.appiumby import AppiumBy
import time

options = AppiumOptions()
options.load_capabilities({
    "platformName": "Android",
    "appium:deviceName": "0000018f0d98764e",
    "appium:appPackage": "com.wgyq.cloudcampus",
    "appium:appActivity": "com.mosant.mosantim.module.user.login.LoginActivity",
    "appium:automationName": "UiAutomator2",
    "appium:skipDeviceInitialization": True,
    "appium:noReset": True,
    "appium:ensureWebviewsHavePages": True,
    "appium:nativeWebScreenshot": True,
    "appium:newCommandTimeout": 3600,
    "appium:connectHardwareKeyboard": True
})


def kongjian():
    # ========== 1. 获取并打印当前页面的activity ==========
    print("===== 当前页面信息 =====")
    time.sleep(2)
    # 获取当前激活的activity（精确）
    current_activity = driver.current_activity
    print(f"当前页面Activity: {current_activity}")
    # 额外补充：获取当前app包名（便于核对）
    current_package = driver.current_package
    print(f"当前App包名: {current_package}\n")

    # ========== 2. 获取控件ID + 对应Text文本 ==========
    print("===== 当前页面所有控件ID及对应文本 =====")

    # 获取所有有resource-id的控件
    elements_with_id = driver.find_elements(
        AppiumBy.XPATH,
        "//*[@resource-id]"
    )

    unique_elements = {}  # 用字典存储：key=控件ID，value=对应的文本（去重）
    for idx, element in enumerate(elements_with_id, 1):
        try:
            # 获取控件ID
            element_id = element.get_attribute("resource-id")
            # 获取控件对应的文本（text属性），无文本则显示"无文本"
            element_text = element.get_attribute("text") or "无文本"

            if element_id:
                # 去重：如果同一ID已存在，只保留第一个非空文本（或合并）
                if element_id not in unique_elements:
                    unique_elements[element_id] = element_text

                # 实时打印每个控件的信息（含序号）
                print(f"{idx}. ID: {element_id} | 文本: {element_text}")
        except Exception as e:
            print(f"获取第{idx}个元素信息失败: {str(e)}")

    # ========== 3. 统计信息 ==========
    print(f"\n===== 统计信息 =====")
    print(f"总计获取到 {len(unique_elements)} 个不重复的控件ID")
    # 可选：打印去重后的控件ID和文本（更简洁）
    print("\n去重后的控件ID及文本：")
    for id_key, text_val in unique_elements.items():
        print(f"ID: {id_key} | 文本: {text_val}")

    # 页面总控件数（含无ID）
    all_elements = driver.find_elements(AppiumBy.XPATH, "//*")
    print(f"\n页面总控件数（含无ID）: {len(all_elements)}")


# 连接Appium服务器
driver = webdriver.Remote("http://127.0.0.1:4723", options=options)
# 等待页面完全加载（根据实际情况调整等待时间）
time.sleep(3)

# 输入密码到指定控件
try:
    if driver.current_activity != "com.mosant.mosantim.module.home.MainActivity":
        # 通过ID查找密码输入框
        et_phone = driver.find_element(AppiumBy.ID, "com.wgyq.cloudcampus:id/et_phone")
        # 点击输入框获取焦点
        et_phone.click()
        time.sleep(2)
        # 清空输入框（如果已有内容）
        et_phone.clear()
        # 输入密码文本
        et_phone_text = "17600000001"  # 请替换为实际密码
        et_phone.send_keys(et_phone_text)

        print(f"成功输入手机: {et_phone_text}")
        time.sleep(2)

        # 可选：隐藏键盘（如果键盘弹出了）
        # driver.hide_keyboard()
        # ---------------------------------------------------------------------------------------------------------------

        text_password = driver.find_element(AppiumBy.ID, "com.wgyq.cloudcampus:id/et_password")

        # 点击输入框获取焦点
        text_password.click()
        time.sleep(2)

        # 清空输入框（如果已有内容）
        text_password.clear()

        # 输入密码文本
        text_password_text = "123456"  # 请替换为实际密码
        text_password.send_keys(text_password_text)

        print(f"成功输入密码: {text_password_text}")
        driver.hide_keyboard()
        # ---------------------------------------------------------------------------------------------------------------

        bt_phoneLogin = driver.find_element(AppiumBy.ID, "com.wgyq.cloudcampus:id/bt_phoneLogin")
        time.sleep(2)
        # 点击输入框获取焦点
        bt_phoneLogin.click()
        print(f"点了登录")

        time.sleep(3)

    kongjian()
    icon_close = driver.find_element(AppiumBy.ID, "com.wgyq.cloudcampus:id/icon_close")
    time.sleep(2)
    # 点击输入框获取焦点
    icon_close.click()
    print(f"点了X")





except Exception as e:
    print(f"失败: {str(e)}")

finally:
    # 确保driver正常退出
    if 'driver' in locals() and driver:
        driver.quit()
        print("\n已关闭Appium驱动连接")