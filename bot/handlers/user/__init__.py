from bot.handlers.user.account_handler import build_account_handlers
from bot.handlers.user.shop_handler import build_shop_handlers
from bot.handlers.user.start_handler import build_start_handlers
from bot.handlers.user.support_handler import build_support_handlers
from bot.handlers.user.wallet_handler import build_wallet_handlers


def register_user_handlers(app) -> None:
    build_start_handlers(app)
    build_shop_handlers(app)
    build_account_handlers(app)
    build_wallet_handlers(app)
    build_support_handlers(app)
