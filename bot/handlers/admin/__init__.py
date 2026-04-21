from bot.handlers.admin.broadcast_handler import build_broadcast_handlers
from bot.handlers.admin.bulk_account_handler import build_bulk_handlers
from bot.handlers.admin.inbound_handler import build_inbound_handlers
from bot.handlers.admin.menu_handler import build_admin_menu_handlers
from bot.handlers.admin.package_handler import build_package_handlers
from bot.handlers.admin.server_handler import build_server_handlers
from bot.handlers.admin.stats_handler import build_stats_handlers


def register_admin_handlers(app) -> None:
    build_admin_menu_handlers(app)
    build_server_handlers(app)
    build_inbound_handlers(app)
    build_package_handlers(app)
    build_bulk_handlers(app)
    build_stats_handlers(app)
    build_broadcast_handlers(app)
