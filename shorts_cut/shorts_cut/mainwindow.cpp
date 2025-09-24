#include "mainwindow.h"
#include "./ui_mainwindow.h"
#include <QDesktopWidget>
#include <QApplication>
#include <QScreen>
#include <QFileDialog>
#include <QMessageBox>
#include <QFile>
#include <QSslConfiguration>
#include <QSslSocket>
#include <QStandardPaths>
#include <QStyle>
#include <QKeyEvent>

MainWindow::MainWindow(QWidget *parent)
    : QMainWindow(parent)
    , ui(new Ui::MainWindow)
    , isSelecting(false)
    , networkManager(new QNetworkAccessManager(this))
    , isTestMode(false)
    , trayIcon(nullptr)
    , trayMenu(nullptr)
    , globalShortcut(nullptr)
{
    ui->setupUi(this);
    
    // 检查命令行参数，如果有-test参数则进入测试模式
    QStringList args = QApplication::arguments();
    if (args.contains("-test")) {
        isTestMode = true;
        // 测试模式下设置截图窗口
        this->setWindowTitle("截图工具");
        this->setWindowFlags(Qt::FramelessWindowHint | Qt::WindowStaysOnTopHint);
        this->setAttribute(Qt::WA_TranslucentBackground);
        
        QDesktopWidget* desktop = QApplication::desktop();
        this->setGeometry(desktop->screenGeometry());
        this->setCursor(Qt::CrossCursor);
        
        QMessageBox::information(this, "测试模式", "进入测试模式，将发送桌面图片到本地服务器");
        startTestMode();
    } else {
        // 正常模式：设置为常驻程序，不显示主窗口
        this->setWindowFlags(Qt::Tool | Qt::FramelessWindowHint); // 设置为工具窗口，无边框
        this->hide(); // 立即隐藏窗口
        setupTrayIcon();
        setupGlobalShortcut();
        // 窗口保持隐藏状态
    }
}

void MainWindow::startTestMode()
{
    QString desktopPath = QStandardPaths::writableLocation(QStandardPaths::DesktopLocation);
    QString testImagePath = desktopPath + "/1.png";
    
    if (QFile::exists(testImagePath)) {
        QMessageBox::information(this, "测试", "找到测试图片: " + testImagePath + "\n正在发送到服务器...");
        sendImageToOCR(testImagePath);
    } else {
        QMessageBox::warning(this, "测试失败", "未找到测试图片: " + testImagePath + "\n请确保桌面存在1.png文件");
        QApplication::quit();
    }
}

MainWindow::~MainWindow()
{
    delete ui;
}

void MainWindow::mousePressEvent(QMouseEvent *event)
{
    qDebug() << "鼠标按下事件，按钮:" << event->button();
    if (event->button() == Qt::LeftButton) {
        isSelecting = true;
        startPoint = event->globalPos();
        endPoint = startPoint;
        selectionRect = QRect(startPoint, endPoint);
        qDebug() << "开始选择，起点:" << startPoint;
        update();
    }
}

void MainWindow::mouseMoveEvent(QMouseEvent *event)
{
    if (isSelecting) {
        endPoint = event->globalPos();
        selectionRect = QRect(startPoint, endPoint).normalized();
        qDebug() << "鼠标移动，选择区域:" << selectionRect;
        update();
    }
}

void MainWindow::mouseReleaseEvent(QMouseEvent *event)
{
    qDebug() << "鼠标释放事件，按钮:" << event->button() << "选择状态:" << isSelecting;
    if (event->button() == Qt::LeftButton && isSelecting) {
        isSelecting = false;
        endPoint = event->globalPos();
        selectionRect = QRect(startPoint, endPoint).normalized();
        qDebug() << "选择完成，区域:" << selectionRect << "尺寸:" << selectionRect.width() << "x" << selectionRect.height();
        
        if (selectionRect.width() > 10 && selectionRect.height() > 10) {
            qDebug() << "开始截图...";
            captureScreen();
        } else {
            qDebug() << "选择区域太小";
            QMessageBox::information(this, "提示", "选择区域太小，请重新选择");
            update();
        }
    }
}

void MainWindow::paintEvent(QPaintEvent *event)
{
    QPainter painter(this);
    
    // 绘制非常淡的半透明背景，让用户能看到屏幕内容
    painter.fillRect(this->rect(), QColor(0, 0, 0, 30)); // 透明度设置为30，非常淡
    
    // 如果正在选择区域，绘制红色边框
    if (isSelecting) {
        QRect localRect = QRect(mapFromGlobal(startPoint), mapFromGlobal(endPoint)).normalized();
        painter.setPen(QPen(Qt::red, 2, Qt::SolidLine));
        painter.drawRect(localRect);
    }
}

void MainWindow::captureScreen()
{
    // 先隐藏窗口，以便截取屏幕内容而不是遮罩
    this->hide();
    
    // 短暂延迟以确保窗口完全隐藏
    QTimer::singleShot(50, this, [this]() {
        QScreen *screen = QGuiApplication::primaryScreen();
        if (!screen) {
            QMessageBox::critical(nullptr, "错误", "无法获取屏幕信息");
            return;
        }
        
        QPixmap screenshot = screen->grabWindow(0, 
            selectionRect.x(), selectionRect.y(), 
            selectionRect.width(), selectionRect.height());
        
        QString imagePath = "./temp_shorts.png";
        if (screenshot.save(imagePath, "PNG")) {
            // 异步发送图片，不阻塞界面
            QTimer::singleShot(100, this, [this, imagePath]() {
                sendImageToOCR(imagePath);
            });
        } else {
            QMessageBox::critical(nullptr, "错误", "保存截图失败");
        }
    });
}

void MainWindow::sendImageToOCR(const QString &imagePath)
{
    qDebug() << "图片路径：" << imagePath;
    QFile imageFile(imagePath);
    if (!imageFile.open(QIODevice::ReadOnly)) {
        QMessageBox::critical(this, "错误", "无法打开图片文件");
        return;
    }
    
    QByteArray imageData = imageFile.readAll();
    imageFile.close();
    
    // 创建multipart/form-data请求
    QHttpMultiPart *multiPart = new QHttpMultiPart(QHttpMultiPart::FormDataType);
    
    // 创建图片部分
    QHttpPart imagePart;
    imagePart.setHeader(QNetworkRequest::ContentTypeHeader, QVariant("image/png"));
    imagePart.setHeader(QNetworkRequest::ContentDispositionHeader, QVariant("form-data; name=\"file\"; filename=\"image.png\""));
    imagePart.setBody(imageData);
    multiPart->append(imagePart);
    
    // 创建请求
    QUrl url("http://127.0.0.1:5000/ocr");
    QNetworkRequest request(url);
    
    // 发送请求
    QNetworkReply *reply = networkManager->post(request, multiPart);
    multiPart->setParent(reply); // 删除回复时自动删除multiPart
    
    // 连接完成信号
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        onUploadFinished(reply);
    });
    
    qDebug() << "已发送multipart/form-data请求到" << url.toString();
}

void MainWindow::onUploadFinished(QNetworkReply *reply)
{
    reply->deleteLater(); // 确保回复对象被删除
    
    if (reply->error() == QNetworkReply::NoError) {
        QByteArray responseData = reply->readAll();
        QString responseString = QString::fromUtf8(responseData);
        
        // 打印服务器返回的识别结果
        qDebug() << "服务器返回的OCR识别结果:" << responseString;
        
        if (isTestMode) {
            QMessageBox::information(this, "测试成功", 
                "测试图片已成功发送到服务器！\n"
                "服务器地址: http://127.0.0.1:5000\n"
                "服务器响应: " + responseString);
            QApplication::quit(); // 测试完成后退出程序
        } else {
            // 常驻模式下，显示识别完成通知
            if (trayIcon) {
                trayIcon->showMessage("OCR结果", "识别结果已经写入剪贴板", QSystemTrayIcon::Information, 0);
            }
        }
    } else {
        QString errorString = reply->errorString();
        
        // 打印错误信息
        qDebug() << "OCR请求错误:" << errorString;
        
        if (isTestMode) {
            QMessageBox::critical(this, "测试失败", 
                "发送测试图片失败！\n"
                "错误信息: " + errorString + "\n"
                "请确保服务器正在运行在 http://127.0.0.1:5000");
            QApplication::quit(); // 测试失败后退出程序
        } else {
            // 常驻模式下，显示错误通知
            if (trayIcon) {
                trayIcon->showMessage("上传失败", "发送图片到OCR服务器失败: " + errorString, QSystemTrayIcon::Critical, 5000);
            }
        }
    }
}

// 设置系统托盘图标
void MainWindow::setupTrayIcon()
{
    if (!QSystemTrayIcon::isSystemTrayAvailable()) {
        QMessageBox::critical(nullptr, "系统托盘", "系统不支持托盘功能");
        return;
    }
    
    // 创建托盘菜单
    trayMenu = new QMenu(this);
    
    QAction *screenshotAction = new QAction("截图", this);
    QAction *quitAction = new QAction("退出", this);
    
    trayMenu->addAction(screenshotAction);
    trayMenu->addSeparator();
    trayMenu->addAction(quitAction);
    
    // 连接菜单动作
    connect(screenshotAction, &QAction::triggered, this, &MainWindow::showScreenshotWindow);
    connect(quitAction, &QAction::triggered, this, &MainWindow::quitApplication);
    
    // 创建托盘图标 - 使用本地图标文件
    trayIcon = new QSystemTrayIcon(this);
    
    // 尝试加载本地图标文件（使用相对路径）
    QString iconPath = "../shorts_cut/icons/skull.png";
    if (QFile::exists(iconPath)) {
        trayIcon->setIcon(QIcon(iconPath));
        qDebug() << "使用图标文件:" << iconPath;
    } else {
        // 如果图标文件不存在，使用默认图标
        trayIcon->setIcon(QIcon::fromTheme("skull", QIcon(":/icons/skull.png")));
        qDebug() << "使用默认图标";
    }
    
    trayIcon->setContextMenu(trayMenu);
    trayIcon->setToolTip("截图OCR工具\n快捷键: Alt+F1");
    
    // 连接托盘图标激活信号
    connect(trayIcon, &QSystemTrayIcon::activated, this, &MainWindow::onTrayIconActivated);
    
    if (trayIcon->isSystemTrayAvailable()) {
        trayIcon->show();
        trayIcon->showMessage("截图OCR工具", "程序已启动到系统托盘\n使用 Alt+F1 快捷键截图", QSystemTrayIcon::Information, 3000);
    } else {
        qDebug() << "系统托盘不可用";
    }
}

// 设置全局快捷键
void MainWindow::setupGlobalShortcut()
{
    // 使用Windows API注册全局快捷键
    registerGlobalHotkey();
}

// 注册全局快捷键
void MainWindow::registerGlobalHotkey()
{
    // 确保窗口已经创建并显示，否则winId()可能无效
    this->showMinimized(); // 最小化显示以确保窗口句柄有效
    this->hide(); // 立即隐藏
    
    // 注册Alt+F1快捷键 (Alt = MOD_ALT, F1 = VK_F1)
    HWND hwnd = (HWND)this->winId();
    if (!hwnd) {
        qDebug() << "无法获取窗口句柄";
        return;
    }
    
    if (!RegisterHotKey(hwnd, 1, MOD_ALT, VK_F1)) {
        DWORD error = GetLastError();
        qDebug() << "注册全局快捷键失败，错误代码:" << error;
    } else {
        qDebug() << "全局快捷键 Alt+F1 注册成功，窗口句柄:" << hwnd;
    }
}

// 注销全局快捷键
void MainWindow::unregisterGlobalHotkey()
{
    UnregisterHotKey((HWND)winId(), 1);
}

// 处理Windows消息
bool MainWindow::nativeEvent(const QByteArray &eventType, void *message, long *result)
{
    MSG* msg = static_cast<MSG*>(message);
    if (msg->message == WM_HOTKEY) {
        if (msg->wParam == 1) {
            // Alt+F1被按下
            showScreenshotWindow();
            *result = 0;
            return true;
        }
    }
    return QMainWindow::nativeEvent(eventType, message, result);
}

// 显示截图窗口
void MainWindow::showScreenshotWindow()
{
    // 重置选择状态
    isSelecting = false;
    startPoint = QPoint();
    endPoint = QPoint();
    selectionRect = QRect();
    
    // 设置窗口为全屏半透明截图窗口
    this->setWindowFlags(Qt::FramelessWindowHint | Qt::WindowStaysOnTopHint);
    this->setAttribute(Qt::WA_TranslucentBackground); // 设置窗口背景透明
    
    QDesktopWidget* desktop = QApplication::desktop();
    this->setGeometry(desktop->screenGeometry());
    
    // 先设置光标再显示窗口
    this->setCursor(Qt::CrossCursor);
    
    this->show();
    this->activateWindow();
    this->raise();
    this->setFocus(); // 强制聚焦到截图窗口
    
    // 确保光标立即更新
    QCursor::setPos(QCursor::pos()); // 强制刷新光标位置
}
// 退出应用程序
void MainWindow::quitApplication()
{
    if (trayIcon) {
        trayIcon->hide();
    }
    QApplication::quit();
}

// 键盘事件处理 - ESC键退出截图
void MainWindow::keyPressEvent(QKeyEvent *event)
{
    if (event->key() == Qt::Key_Escape) {
        qDebug() << "ESC键被按下，退出截图模式";
        
        // 重置选择状态
        isSelecting = false;
        startPoint = QPoint();
        endPoint = QPoint();
        selectionRect = QRect();
        
        // 隐藏窗口并恢复为常驻模式
        this->hide();
        this->setWindowFlags(Qt::Tool | Qt::FramelessWindowHint);
        
        qDebug() << "已退出截图模式";
    } else {
        // 其他按键传递给基类处理
        QMainWindow::keyPressEvent(event);
    }
}

// 托盘图标激活处理
void MainWindow::onTrayIconActivated(QSystemTrayIcon::ActivationReason reason)
{
    switch (reason) {
    case QSystemTrayIcon::DoubleClick:
        showScreenshotWindow();
        break;
    case QSystemTrayIcon::Trigger:
        // 单击显示菜单（由系统自动处理）
        break;
    default:
        break;
    }
}
