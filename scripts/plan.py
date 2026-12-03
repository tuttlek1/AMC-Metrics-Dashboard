#!/usr/bin/env python3
"""Lists every connector call the dashboard snapshot needs, with exact arguments.

  python3 scripts/plan.py            -> writes data/plan.json and prints the calls (phase 1)
  python3 scripts/plan.py devices    -> after brevo_campaigns@all is recorded, adds one Brevo
                                        device call per campaign (phase 2) and prints them

Each call has an "id". Make the call with the named connector and tool, using "args" exactly,
then save the answer with:  python3 scripts/record.py <id> <file-with-the-answer>
"""
import json, sys, os
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, 'data', 'plan.json')
RAW = os.path.join(ROOT, 'data', 'raw')

AMC_FIRST = '2026-08-03'   # first day AMC has website data ("All time" for AMC)
BSN_FIRST = '2026-05-01'   # "All time" for Bristol Sessions Nights: the month of the first Night (before that the
                           # accounts were inactive, and skipping it keeps each update small)
GA = '548276839'
FB = ['1162549240282924', '1108735148987686']
IG = ['17841442564525884', '17841443532620985']
PL_WS = '5JavHhrQkKe4LZeAf'
PL_AMC = ['7nb9C3Nsy2NpYjHCC', 'efucA4tafuGKL5cSn']
PL_BSN = ['2C9ncxhYfvut9Kt8b', '4JjP2ZxndbNPNCvfg']


def eastern_today():
    # Eastern time without extra packages: UTC-5 (or -4 in daylight time, Mar-Nov approximation).
    now = datetime.now(timezone.utc)
    y = now.year
    def nth_sunday(month, n):
        d = date(y, month, 1)
        d += timedelta(days=(6 - d.weekday()) % 7)
        return d + timedelta(weeks=n - 1)
    dst = nth_sunday(3, 2) <= now.date() < nth_sunday(11, 1)
    return (now + timedelta(hours=-4 if dst else -5)).date()


def windsor(fields, start, end, connector='googleanalytics4', accounts=None):
    return {'connector': connector, 'accounts': accounts or [GA], 'fields': fields,
            'date_from': start, 'date_to': end, 'reasoning': 'AMC metrics dashboard snapshot'}


def build_plan():
    end = eastern_today() - timedelta(days=1)
    e = end.isoformat()
    presets = {
        '14': {'start': (end - timedelta(days=13)).isoformat(), 'end': e},
        '28': {'start': (end - timedelta(days=27)).isoformat(), 'end': e},
        'all': {'amc': AMC_FIRST, 'bsn': BSN_FIRST, 'end': e},
    }
    calls = []
    add = lambda id, conn, tool, args, note='': calls.append({'id': id, 'connector': conn, 'tool': tool, 'args': args, 'note': note})

    # Refresh Planable's post stats first so rankings are current.
    add('planable_refresh', 'Planable', 'refresh_post_metrics', {'workspaceId': PL_WS, 'pageIds': PL_AMC + PL_BSN, 'startDate': BSN_FIRST + 'T00:00:00.000Z', 'endDate': e + 'T23:59:59.999Z'}, 'do this first; nothing to record')

    # Website totals that can't be added up by day: one call per preset.
    ga = {
        'ga_totals': ['totalusers', 'newusers', 'sessions', 'engaged_sessions', 'user_engagement_duration', 'engagement_rate'],
        'ga_channels': ['session_default_channel_group', 'sessions', 'totalusers', 'engaged_sessions'],
        'ga_events': ['event_name', 'event_count'],
        'ga_geo': ['region', 'city', 'totalusers', 'sessions', 'engaged_sessions'],
        'ga_tech': ['devicecategory', 'new_vs_returning', 'totalusers', 'sessions', 'engaged_sessions'],
        'ga_email_visits': ['session_source_medium', 'sessions', 'totalusers', 'engaged_sessions'],
    }
    for k in ['14', '28', 'all']:
        st = AMC_FIRST if k == 'all' else presets[k]['start']
        for id, f in ga.items():
            add(id + '@' + k, 'Windsor.ai', 'get_data', windsor(f, st, e))

    # Daily or dated data: fetched once for all time, cut to each range in the page.
    add('ga_daily@all', 'Windsor.ai', 'get_data', windsor(['date', 'totalusers', 'newusers', 'sessions', 'engaged_sessions'], AMC_FIRST, e))
    add('fb_daily@all', 'Windsor.ai', 'get_data', windsor(['account_id', 'date', 'page_fans', 'page_impressions', 'page_impressions_unique', 'page_post_engagements', 'page_views_total'], BSN_FIRST, e, 'facebook_organic', FB))
    add('ig_daily@all', 'Windsor.ai', 'get_data', windsor(['account_id', 'date', 'followers_count', 'reach_1d', 'views', 'total_interactions'], BSN_FIRST, e, 'instagram', IG))
    add('fb_posts@all', 'Windsor.ai', 'get_data', windsor(['account_id', 'post_id', 'post_created_time', 'post_clicks_by_type_link_clicks', 'post_clicks', 'post_impressions_unique'], BSN_FIRST, e, 'facebook_organic', FB))
    add('brevo_campaigns@all', 'Brevo', 'email_campaign_management_get_email_campaigns', {'status': 'sent', 'statistics': 'globalStats', 'excludeHtmlContent': True, 'limit': 100, 'startDate': BSN_FIRST + 'T00:00:00.000Z', 'endDate': e + 'T23:59:59.999Z'})
    add('brevo_links@all', 'Brevo', 'email_campaign_management_get_email_campaigns', {'status': 'sent', 'statistics': 'linksStats', 'excludeHtmlContent': True, 'limit': 100, 'startDate': BSN_FIRST + 'T00:00:00.000Z', 'endDate': e + 'T23:59:59.999Z'})
    add('planable_posts@all', 'Planable', 'get_post_metrics', {'workspaceId': PL_WS, 'pageIds': PL_AMC, 'limit': 100, 'startDate': BSN_FIRST + 'T00:00:00.000Z', 'endDate': e + 'T23:59:59.999Z'}, 'if hasMore is true, repeat with offset 100, 200... and record as planable_posts@all#100 etc.')
    add('bsn_posts@all', 'Planable', 'get_post_metrics', {'workspaceId': PL_WS, 'pageIds': PL_BSN, 'limit': 100, 'startDate': BSN_FIRST + 'T00:00:00.000Z', 'endDate': e + 'T23:59:59.999Z'}, 'if hasMore is true, repeat with offset 100, 200... and record as bsn_posts@all#100 etc.')
    add('ig_trend@all', 'Planable', 'get_competitor_metrics_trend', {'workspaceId': PL_WS, 'pageId': PL_AMC[1], 'startDate': BSN_FIRST + 'T00:00:00.000Z', 'endDate': e + 'T23:59:59.999Z'})
    add('bsn_ig_trend@all', 'Planable', 'get_competitor_metrics_trend', {'workspaceId': PL_WS, 'pageId': PL_BSN[1], 'startDate': BSN_FIRST + 'T00:00:00.000Z', 'endDate': e + 'T23:59:59.999Z'})

    # Snapshots that don't depend on dates.
    add('brevo_list', 'Brevo', 'lists_get_list', {'listId': 3})
    add('brevo_contacts', 'Brevo', 'contacts_get_contacts', {'listIds': [3], 'limit': 1000}, 'if count > 1000, repeat with offset 1000 and record as brevo_contacts#1000')
    for id, acc, f in [('amc_ig_demo', IG[0], ['audience_gender_age_name', 'audience_gender_age_size']), ('amc_ig_city', IG[0], ['city', 'audience_city_size']),
                       ('bsn_ig_demo', IG[1], ['audience_gender_age_name', 'audience_gender_age_size']), ('bsn_ig_city', IG[1], ['city', 'audience_city_size'])]:
        add(id, 'Windsor.ai', 'get_data', {'connector': 'instagram', 'accounts': [acc], 'fields': f, 'date_preset': 'last_7d', 'reasoning': 'AMC metrics dashboard snapshot'})

    return {'generatedFor': e, 'presets': presets, 'calls': calls}


def device_calls(plan):
    path = os.path.join(RAW, 'brevo_campaigns@all.json')
    if not os.path.exists(path):
        sys.exit('Record brevo_campaigns@all first.')
    ans = json.load(open(path))
    out = []
    for c in (ans.get('campaigns') or [])[:25]:
        out.append({'id': 'brevo_device@%s' % c['id'], 'connector': 'Brevo', 'tool': 'email_campaign_management_get_email_campaign',
                    'args': {'campaignId': c['id'], 'statistics': 'statsByDevice', 'excludeHtmlContent': True}, 'note': ''})
    plan['calls'] = [x for x in plan['calls'] if not x['id'].startswith('brevo_device@')] + out
    return plan, out


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'devices':
        plan = json.load(open(PLAN))
        plan, out = device_calls(plan)
        json.dump(plan, open(PLAN, 'w'), indent=1)
        print(json.dumps(out, indent=1))
    else:
        os.makedirs(RAW, exist_ok=True)
        for f in os.listdir(RAW):
            os.remove(os.path.join(RAW, f))
        plan = build_plan()
        json.dump(plan, open(PLAN, 'w'), indent=1)
        print(json.dumps(plan['calls'], indent=1))
