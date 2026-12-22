"""Jinja loader for the VUI templates kept in templates.yaml.

The original app used flask-ask, which quietly registered this loader with the
Flask app so ``render_template("welcome")`` could read templates.yaml. ask-sdk
knows nothing about Flask, so the loader moves here, next to the app.
"""
import os

import yaml
from jinja2 import BaseLoader, TemplateNotFound


class YamlTemplateLoader(BaseLoader):
    def __init__(self, app, path="templates.yaml"):
        self.path = os.path.join(app.root_path, path)
        self.mapping = {}
        self.last_mtime = None
        self._reload_mapping()

    def _reload_mapping(self):
        if os.path.isfile(self.path):
            self.last_mtime = os.path.getmtime(self.path)
            with open(self.path) as f:
                self.mapping = yaml.safe_load(f.read()) or {}

    def get_source(self, environment, template):
        if not os.path.isfile(self.path):
            raise TemplateNotFound(template)
        if self.last_mtime != os.path.getmtime(self.path):
            self._reload_mapping()
        if template in self.mapping:
            source = self.mapping[template]
            return source, None, lambda: source == self.mapping.get(template)
        raise TemplateNotFound(template)
