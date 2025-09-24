#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>
#include <QPoint>
#include <QRect>
#include <QPixmap>
#include <QMouseEvent>
#include <QPainter>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QHttpMultiPart>
#include <QHttpPart>
#include <QBuffer>
#include <QTimer>
#include <QSystemTrayIcon>
#include <QMenu>
#include <QAction>
#include <QKeySequence>
#include <QShortcut>
#include <QApplication>
#include <QAbstractNativeEventFilter>
#include <windows.h>

QT_BEGIN_NAMESPACE
namespace Ui {
class MainWindow;
}
QT_END_NAMESPACE

class MainWindow : public QMainWindow
{
    Q_OBJECT

public:
    MainWindow(QWidget *parent = nullptr);
    ~MainWindow();

protected:
    void mousePressEvent(QMouseEvent *event) override;
    void mouseMoveEvent(QMouseEvent *event) override;
    void mouseReleaseEvent(QMouseEvent *event) override;
    void paintEvent(QPaintEvent *event) override;
    void keyPressEvent(QKeyEvent *event) override;

private:
    Ui::MainWindow *ui;
    bool isSelecting;
    QPoint startPoint;
    QPoint endPoint;
    QRect selectionRect;
    QNetworkAccessManager *networkManager;
    bool isTestMode;
    QSystemTrayIcon *trayIcon;
    QMenu *trayMenu;
    QShortcut *globalShortcut;
    bool nativeEvent(const QByteArray &eventType, void *message, long *result) override;
    
    void captureScreen();
    void sendImageToOCR(const QString &imagePath);
    void onUploadFinished(QNetworkReply *reply);
    void startTestMode();
    void setupTrayIcon();
    void setupGlobalShortcut();
    void showScreenshotWindow();
    void quitApplication();
    void registerGlobalHotkey();
    void unregisterGlobalHotkey();
private slots:
    void onTrayIconActivated(QSystemTrayIcon::ActivationReason reason);
};
#endif // MAINWINDOW_H
