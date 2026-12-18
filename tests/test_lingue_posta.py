"""Classificazione delle email in inglese, francese, spagnolo, russo e cinese, senza peggiorare l'italiano.
Uso: python tests/test_lingue_posta.py"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["TKISCR_DATA"] = tempfile.mkdtemp(prefix="tkiscr-lingue-")
os.environ["TKISCR_LINGUA"] = "it"
for flusso in (sys.stdout, sys.stderr):
    flusso.reconfigure(encoding="utf-8", errors="replace")
from tkiscrizioni import classify as C, mailscan  # noqa: E402

A, S, P, L = C.F_ACCOUNT, C.F_SECURITY, C.F_PURCHASE, C.F_LIST
CASI = {
    # inglese
    "Welcome to Canva": A, "Please verify your email address": A, "Thanks for signing up": A,
    "Your verification code is 482913": S, "Reset your password": S, "Security alert: new sign-in": S,
    "Your order has shipped": P, "Receipt for your payment": P, "Our monthly newsletter": L,
    "How to unsubscribe from these emails": L,
    # francese
    "Bienvenue chez Papeterie du Lac": A, "Confirmez votre adresse e-mail": A, "Vérifiez votre adresse email": A,
    "Votre compte a été créé": A, "Merci pour votre inscription": A, "Activez votre compte": A,
    "Réinitialisez votre mot de passe": S, "Votre code de vérification": S, "Nouvelle connexion à votre compte": S,
    "Alerte de sécurité": S, "Votre commande a été expédiée": P, "Votre facture de mars": P,
    "Votre colis est en route": P, "Confirmation de réservation": P, "Se désinscrire de nos e-mails": L,
    "Vous pouvez vous désabonner": L, "Lettre d'information de mai": L,
    # spagnolo
    "¡Bienvenida a Librería Luna!": A, "Confirma tu dirección de correo": A, "Confirma tu correo electrónico": A,
    "Verifica tu cuenta": A, "Gracias por registrarte": A, "Tu cuenta ha sido creada": A,
    "Restablece tu contraseña": S, "Tu código de verificación": S, "Nuevo inicio de sesión": S,
    "Tu pedido está en camino": P, "Factura de tu compra": P, "Reserva confirmada": P,
    "Cómo darse de baja del boletín": L, "Boletín de la semana": L,
    # russo
    "Добро пожаловать в «Книжный двор»": A, "Подтвердите свой адрес электронной почты": A,
    "Подтверждение регистрации": A, "Активируйте ваш аккаунт": A, "Спасибо за регистрацию!": A,
    "Учётная запись создана": A, "Сброс пароля": S, "Код подтверждения: 4821": S,
    "Новый вход в аккаунт": S, "Вход с нового устройства": S, "Ваш заказ отправлен": P,
    "Счёт за ноябрь": P, "Оплата прошла успешно": P, "Электронный билет": P,
    "Отписаться от рассылки": L, "Еженедельная рассылка": L,
    # cinese
    "欢迎加入山月书店": A, "请验证您的邮箱": A, "确认您的电子邮件地址": A, "注册成功": A, "激活您的账户": A,
    "您的验证码是 482913": S, "重置密码": S, "新设备登录提醒": S, "您的订单已发货": P, "电子发票": P,
    "退款已到账": P, "如何退订邮件": L, "取消订阅": L, "本月电子报": L,
    # italiano
    "Benvenuto su Netflix!": A, "Conferma il tuo indirizzo email": A, "Ti sei iscritto alla newsletter": A | L,
    "Il tuo codice di verifica: 482913": S, "Avviso di sicurezza": S, "Ricevuta del tuo pagamento": P,
    "Il tuo pacco è stato spedito": P,
}
# oggetti senza segnali: le parole delle altre lingue non devono farli scattare
NIENTE = ("Saldi fino al 70%", "Novità della settimana", "Compra ora, paga dopo", "Le offerte del mese",
          "Ci vediamo domani", "Riunione di lunedì", "Auguri di buon compleanno", "Lettera da casa",
          "Recupero crediti formativi", "Il codice della strada cambia", "See you tomorrow", "À demain",
          "Nos vemos mañana", "Увидимся завтра", "明天见", "Promozione di primavera", "Conto alla rovescia")
sbagliati = []
for oggetto, attesi in CASI.items():
    f = C.flags_for(oggetto, "", "")
    if f & attesi != attesi:
        sbagliati.append(f"{oggetto!r}: segnali {f}, attesi {attesi}")
for oggetto in NIENTE:
    f = C.flags_for(oggetto, "", "")
    if f:
        sbagliati.append(f"{oggetto!r}: segnali {f}, non ne doveva avere")
for nome, testo in (("account", C._ACCOUNT_LINGUE), ("sicurezza", C._SECURITY_LINGUE), ("acquisti", C._PURCHASE_LINGUE),
                    ("newsletter", C._RX_LIST.pattern)):
    if C._norm(testo) != testo:
        sbagliati.append(f"parole di «{nome}» con maiuscole o accenti: non combacerebbero mai")
for cartella in ("Éléments envoyés", "Brouillons", "Corbeille", "Courrier indésirable", "INBOX/Enviados", "Papelera",
                 "Отправленные", "Черновики", "Корзина", "Спам", "已发送", "草稿箱", "垃圾邮件", "Sent", "Cestino"):
    if not mailscan._SKIP_NAMES.search(cartella):
        sbagliati.append(f"cartella da saltare non riconosciuta: {cartella}")
for cartella in ("INBOX", "Lavoro", "Factures", "Facturas", "Работа", "工作", "Acquisti"):
    if mailscan._SKIP_NAMES.search(cartella):
        sbagliati.append(f"cartella saltata per sbaglio: {cartella}")
print("\n".join(sbagliati) or f"TUTTO OK: {len(CASI)} oggetti con segnali, {len(NIENTE)} senza, cartelle")
sys.exit(1 if sbagliati else 0)
