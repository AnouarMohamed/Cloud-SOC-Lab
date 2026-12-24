"""Build the OpenSearch saved-object bundle from the dashboard definitions."""

import json
from pathlib import Path


INDEX_ID = "secucorp-wazuh-alerts"
INDEX_REF = "kibanaSavedObjectMeta.searchSourceJSON.index"
PANEL_VERSION = "2.19.7"
OUTPUT = Path(__file__).resolve().parents[1] / "detections/dashboard/secucorp-soc.ndjson"
objects = []


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def save(kind, slug, attributes, references=()):
    object_id = f"secucorp-{slug}"
    objects.append({
        "id": object_id, "type": kind, "attributes": attributes,
        "references": list(references),
    })
    return object_id


def query(expression):
    return {"language": "lucene", "query": expression}


def source(expression="", *, indexed=True):
    result = {"query": query(expression), "filter": []}
    if indexed:
        result["indexRefName"] = INDEX_REF
    return {"searchSourceJSON": dump(result)}


index_reference = [{"id": INDEX_ID, "type": "index-pattern", "name": INDEX_REF}]


def visualization(slug, title, kind, params, aggs, expression="", description=""):
    return save("visualization", slug, {
        "title": title,
        "description": description,
        "uiStateJSON": "{}",
        "visState": dump({"title": title, "type": kind, "params": params, "aggs": aggs}),
        "kibanaSavedObjectMeta": source(expression, indexed=kind != "markdown"),
    }, () if kind == "markdown" else index_reference)


def aggregation(agg_id, kind, schema, **params):
    return {"id": agg_id, "enabled": True, "type": kind, "schema": schema, "params": params}


def count():
    return aggregation("1", "count", "metric")


def metric(slug, title, expression="", distinct="", description=""):
    agg = aggregation("1", "cardinality", "metric", field=distinct) if distinct else count()
    return visualization(slug, title, "metric", {
        "type": "metric", "metric": {
            "percentageMode": False, "useRanges": False, "colorSchema": "Green to Red",
            "metricColorMode": "None", "colorsRange": [{"from": 0, "to": 10000}],
            "labels": {"show": False}, "invertColors": False, "style": {
                "bgFill": "#000", "bgColor": False, "labelColor": False,
                "subText": "", "fontSize": 44,
            },
        },
    }, [agg], expression, description)


def breakdown(slug, title, field, expression="", size=7):
    return visualization(slug, title, "table", {
        "perPage": size, "showPartialRows": False, "showMetricsAtAllLevels": False,
        "showTotal": False, "totalFunc": "sum",
    }, [
        count(), aggregation("2", "terms", "bucket", field=field, orderBy="1",
                             order="desc", size=size, otherBucket=False, missingBucket=False),
    ], expression)


def timeline():
    return visualization("soc-timeline", "Alert volume over time", "line", {
        "type": "line", "grid": {"categoryLines": False},
        "categoryAxes": [{"id": "CategoryAxis-1", "type": "category", "position": "bottom",
                          "show": True, "style": {}, "scale": {"type": "linear"},
                          "labels": {"show": True, "truncate": 100}, "title": {}}],
        "valueAxes": [{"id": "ValueAxis-1", "name": "LeftAxis-1", "type": "value",
                       "position": "left", "show": True, "style": {}, "scale": {"type": "linear"},
                       "labels": {"show": True, "rotate": 0, "filter": False},
                       "title": {"text": "Alerts"}}],
        "seriesParams": [{"show": True, "type": "line", "mode": "normal",
                          "data": {"label": "Count", "id": "1"}, "valueAxis": "ValueAxis-1",
                          "drawLinesBetweenPoints": True, "showCircles": True}],
        "addTooltip": True, "addLegend": False, "legendPosition": "right",
        "times": [], "addTimeMarker": False, "thresholdLine": {"show": False},
    }, [
        count(), aggregation("2", "date_histogram", "segment", field="timestamp",
                             interval="auto", min_doc_count=0, extended_bounds={}),
    ])


def search(slug, title, columns, expression="", description=""):
    return save("search", slug, {
        "title": title, "description": description, "columns": columns,
        "sort": [["timestamp", "desc"]], "kibanaSavedObjectMeta": source(expression),
    }, index_reference)


def dashboard(slug, title, description, rows, expression=""):
    panels = []
    references = []
    y = 0
    for height, ids in rows:
        width = 48 // len(ids)
        for x, object_id in enumerate(ids):
            ref = next(obj for obj in objects if obj["id"] == object_id)
            index = str(len(panels) + 1)
            name = f"panel_{index}"
            panels.append({
                "panelIndex": index, "panelRefName": name, "type": ref["type"],
                "version": PANEL_VERSION,
                "gridData": {"x": x * width, "y": y, "w": width, "h": height, "i": index},
                "embeddableConfig": {},
            })
            references.append({"name": name, "type": ref["type"], "id": object_id})
        y += height
    save("dashboard", slug, {
        "title": title, "description": description, "panelsJSON": dump(panels),
        "optionsJSON": dump({"useMargins": True, "hidePanelTitles": False}),
        "timeRestore": True, "timeFrom": "now-48h", "timeTo": "now",
        "version": 1, "kibanaSavedObjectMeta": source(expression, indexed=False),
    }, references)


def build():
    field_types = {
        "date": ["timestamp"],
        "long": ["rule.level"],
        "keyword": [
            "agent.name", "rule.id", "rule.groups", "rule.description", "rule.mitre.id",
            "decoder.name", "data.srcip", "data.src_ip", "data.dest_ip", "data.dstuser",
            "data.win.eventdata.ipAddress", "data.win.eventdata.targetUserName",
            "data.alert.signature", "data.output_fields.k8s.ns.name",
            "data.output_fields.k8s.pod.name", "data.output_fields.proc.name",
            "data.priority", "data.objectRef.namespace", "data.objectRef.name",
            "data.user.username", "data.responseStatus.code", "data.auditID",
        ],
    }
    fields = [
        {"name": name, "type": {"date": "date", "long": "number", "keyword": "string"}[kind],
         "esTypes": [kind], "searchable": True, "aggregatable": True, "readFromDocValues": True}
        for kind, names in field_types.items() for name in names
    ]
    save("index-pattern", "wazuh-alerts", {
        "title": "wazuh-alerts-4.x-*", "timeFieldName": "timestamp", "fields": dump(fields),
    })
    links = [
        ("SOC overview", "soc-overview"), ("Identity & endpoint", "soc-identity"),
        ("Network & web", "soc-network"), ("Kubernetes", "soc-kubernetes"),
    ]
    nav = visualization("soc-nav", "Investigation dashboards", "markdown", {
        "markdown": " · ".join(
            f"[{title}](/app/dashboards#/view/secucorp-{slug})"
            for title, slug in links
        ),
        "openLinksInNewTab": False,
    }, [])
    total = metric("soc-total", "Indexed alerts")
    critical = metric("soc-high", "Alerts at level 10 or higher", "rule.level:[10 TO *]")
    agents = metric("soc-reporting", "Reporting agents in range", distinct="agent.name")
    hosts = breakdown("soc-hosts", "Events per host", "agent.name")
    severity = breakdown("soc-severity", "Alerts by severity", "rule.level")
    detections = breakdown("soc-detections", "Common detections", "rule.description")
    sources = breakdown("soc-sources", "Source IP addresses", "data.srcip")
    tactic = breakdown("soc-mitre", "MITRE ATT&CK techniques", "rule.mitre.id")
    triage = search("soc-queue", "Recent high-severity alerts",
                    ["rule.level", "agent.name", "rule.id", "rule.description", "data.srcip"],
                    "rule.level:[10 TO *]")
    trend = timeline()
    auth_success = "rule.groups:authentication_success"
    auth_failure = "rule.groups:(authentication_failed OR authentication_failures)"
    failed = metric("soc-login-failed", "Failed authentication alerts", auth_failure)
    succeeded = metric("soc-login-ok", "Successful authentication alerts", auth_success)

    dashboard("soc-overview", "SecuCorp SOC overview",
              "Triage indexed Wazuh alerts. Reporting agents counts historical contributors.",
              [(4, [nav]), (7, [total, critical, agents]), (13, [trend]),
               (7, [failed, succeeded]), (12, [severity, hosts]),
               (17, [triage]), (13, [detections, tactic, sources])])

    identity = (
        "rule.groups:(authentication_failed OR authentication_failures OR authentication_success "
        "OR secucorp_auth OR secucorp_iam OR secucorp_execution OR secucorp_discovery "
        "OR secucorp_persistence OR secucorp_evasion OR sysmon OR auditd)"
    )
    windows_sources = breakdown("soc-win-ip", "Windows logon source IPs",
                                "data.win.eventdata.ipAddress")
    identity_events = search("soc-identity-events", "Identity and endpoint alert details",
                             ["agent.name", "rule.id", "rule.description", "data.srcip",
                              "data.win.eventdata.targetUserName", "data.dstuser"])
    dashboard("soc-identity", "SecuCorp identity & endpoint",
              "Investigate login outcomes, account changes and endpoint detections.",
              [(4, [nav]), (7, [failed, succeeded, critical]),
               (12, [trend]), (13, [hosts, sources, windows_sources]),
               (18, [identity_events])], identity)

    network = (
        "rule.groups:(secucorp_network OR secucorp_web OR secucorp_c2 OR suricata OR zeek "
        "OR web OR web_accesslog) OR decoder.name:(suricata OR zeek)"
    )
    network_events = search("soc-network-events", "Network and web alert details",
                            ["agent.name", "rule.id", "rule.description", "data.srcip",
                             "data.src_ip", "data.dest_ip", "data.alert.signature"])
    dashboard("soc-network", "SecuCorp network & web",
              "Investigate firewall, mirrored sensor and web alerts received by Wazuh.",
              [(4, [nav]), (7, [
                  total, metric("soc-scans", "Correlated scan alerts", "rule.groups:secucorp_scan"),
                  metric("soc-web", "SecuCorp web alerts", "rule.groups:secucorp_web"),
              ]), (13, [trend]), (13, [
                  sources, breakdown("soc-sensor-ip", "Sensor source IPs", "data.src_ip"), detections,
              ]), (18, [network_events])], network)

    k8s = "agent.name:secucorp-k3s AND rule.groups:secucorp_kubernetes"
    falco = "rule.id:100900"
    audit = "rule.id:100901"
    falco_events = search("soc-falco-events", "Falco runtime alert details",
                          ["rule.id", "data.output_fields.k8s.ns.name",
                           "data.output_fields.k8s.pod.name", "data.output_fields.proc.name",
                           "data.priority", "rule.description"], falco)
    audit_events = search("soc-k8s-audit-events", "Kubernetes admission alert details",
                          ["rule.id", "data.objectRef.namespace", "data.objectRef.name",
                           "data.user.username", "data.responseStatus.code", "data.auditID"], audit)
    dashboard("soc-kubernetes", "SecuCorp Kubernetes telemetry",
              "Workload shell events and Pod Security denials from the pilot namespace.",
              [(4, [nav]), (7, [
                  total, metric("soc-falco", "Falco workload shell alerts", falco),
                  metric("soc-k8s-audit", "Pod Security admission denials", audit),
              ]), (12, [trend]), (15, [falco_events]), (15, [audit_events])], k8s)


if __name__ == "__main__":
    build()
    OUTPUT.write_text("".join(dump(obj) + "\n" for obj in objects), encoding="utf-8")
