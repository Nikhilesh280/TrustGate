"""Rotate or revoke the operator-managed credential for one demo workspace."""

import argparse
import getpass
import os
import re

from sqlalchemy import select, update

from app import db
from app.models import Connector, Workspace
from app.services import digest


def change_credential(session, workspace_name, replacement=None):
    workspace = session.scalar(select(Workspace).where(Workspace.name == workspace_name).with_for_update())
    if workspace is None:
        raise ValueError("Workspace was not found.")
    if replacement is not None:
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,512}", replacement):
            raise ValueError("Use a fresh random URL-safe credential of 32 to 512 characters.")
        token_hash = digest(replacement)
        if session.scalar(select(Connector.id).where(Connector.token_hash == token_hash)):
            raise ValueError("This credential has already been issued. Supply a fresh one.")
    session.execute(update(Connector).where(Connector.workspace_id == workspace.id).values(is_active=False))
    if replacement is not None:
        session.add(Connector(workspace_id=workspace.id, token_hash=token_hash, scopes=["read", "submit"]))
    session.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["revoke", "rotate"])
    parser.add_argument("--workspace", help="Exact workspace name (defaults to DEMO_WORKSPACE)")
    args = parser.parse_args()
    name = args.workspace or os.getenv("DEMO_WORKSPACE", "Meridian Demo")
    replacement = getpass.getpass("New high-entropy connector credential: ") if args.action == "rotate" else None
    try:
        with db.SessionLocal.begin() as session:
            change_credential(session, name, replacement)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print("Workspace connector credential rotated." if replacement is not None else "Workspace connector access revoked.")
