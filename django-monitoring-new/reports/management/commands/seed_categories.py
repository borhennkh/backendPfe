from django.core.management.base import BaseCommand

from reports.models import AppCategory


SEED = {
    # Games
    'com.roblox.client': 'Games',
    'com.mojang.minecraftpe': 'Games',
    'com.epicgames.fortnite': 'Games',
    'com.supercell.clashofclans': 'Games',
    'com.supercell.clashroyale': 'Games',
    'com.supercell.brawlstars': 'Games',
    'com.king.candycrushsaga': 'Games',
    'com.kiloo.subwaysurf': 'Games',
    'com.innersloth.spacemafia': 'Games',
    'com.innersloth.amongus': 'Games',
    'com.rovio.angrybirds': 'Games',
    'com.miniclip.eightballpool': 'Games',
    'com.dts.freefireth': 'Games',
    'com.tencent.ig': 'Games',  # PUBG mobile
    'com.activision.callofduty.shooter': 'Games',
    'com.mihoyo.genshinimpact': 'Games',
    'com.ea.gp.fifamobile': 'Games',
    'com.hypergryph.arknights': 'Games',
    'com.nintendo.zaga': 'Games',
    'com.dreamgames.royalmatch': 'Games',
    'com.voodoo.helixjump': 'Games',
    'com.chess': 'Games',
    'com.chess.chesskid': 'Games',

    # Social
    'com.instagram.android': 'Social',
    'com.facebook.katana': 'Social',
    'com.facebook.lite': 'Social',
    'com.snapchat.android': 'Social',
    'com.twitter.android': 'Social',
    'com.zhiliaoapp.musically': 'Social',   # TikTok
    'com.reddit.frontpage': 'Social',
    'com.pinterest': 'Social',
    'com.linkedin.android': 'Social',
    'com.bereal.ft': 'Social',
    'com.tumblr': 'Social',
    'com.instagram.threadsapp': 'Social',
    'com.instagram.barcelona': 'Social',

    # Communication
    'com.whatsapp': 'Communication',
    'org.telegram.messenger': 'Communication',
    'com.discord': 'Communication',
    'com.facebook.orca': 'Communication',   # Messenger
    'com.facebook.mlite': 'Communication',
    'com.tencent.mm': 'Communication',      # WeChat
    'com.viber.voip': 'Communication',
    'org.thoughtcrime.securesms': 'Communication',  # Signal
    'com.skype.raider': 'Communication',
    'us.zoom.videomeetings': 'Communication',
    'com.google.android.apps.meetings': 'Communication',
    'com.google.android.apps.tachyon': 'Communication',  # Google Duo/Meet
    'com.Slack': 'Communication',
    'com.microsoft.teams': 'Communication',
    'com.google.android.gm': 'Communication',          # Gmail
    'com.google.android.apps.messaging': 'Communication',  # Messages
    'com.samsung.android.messaging': 'Communication',
    'com.google.android.dialer': 'Communication',
    'com.samsung.android.incallui': 'Communication',

    # Education
    'com.duolingo': 'Education',
    'org.khanacademy.android': 'Education',
    'org.coursera.android': 'Education',
    'org.edx.mobile': 'Education',
    'com.brilliant.android': 'Education',
    'com.microblink.photomath': 'Education',
    'com.quizlet.quizletandroid': 'Education',
    'org.wikipedia': 'Education',
    'com.babbel.mobile.android.en': 'Education',
    'com.memrise.android.memrisecompanion': 'Education',
    'com.bagatrix.mathway.android': 'Education',
    'com.google.android.apps.classroom': 'Education',
    'org.geogebra.android': 'Education',
    'com.ichi2.anki': 'Education',

    # Entertainment
    'com.google.android.youtube': 'Entertainment',
    'com.google.android.apps.youtube.kids': 'Entertainment',
    'com.google.android.apps.youtube.music': 'Entertainment',
    'com.netflix.mediaclient': 'Entertainment',
    'com.spotify.music': 'Entertainment',
    'tv.twitch.android.app': 'Entertainment',
    'com.disney.disneyplus': 'Entertainment',
    'com.amazon.avod.thirdpartyclient': 'Entertainment',    # Prime Video
    'com.hulu.plus': 'Entertainment',
    'com.hbo.hbonow': 'Entertainment',
    'com.shazam.android': 'Entertainment',
    'com.soundcloud.android': 'Entertainment',
    'com.audible.application': 'Entertainment',
    'deezer.android.app': 'Entertainment',
    'com.aspiro.tidal': 'Entertainment',
    'com.apple.android.music': 'Entertainment',
    'com.amazon.mp3': 'Entertainment',
    'com.crunchyroll.crunchyroid': 'Entertainment',
    'com.peacocktv.peacockandroid': 'Entertainment',
    'com.cbs.app': 'Entertainment',
    'tv.plex.labs.plexamp': 'Entertainment',
}


class Command(BaseCommand):
    help = 'Seed the AppCategory table with a curated list of common packages.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--overwrite',
            action='store_true',
            help='Overwrite existing entries regardless of source',
        )

    def handle(self, *args, **options):
        overwrite = options['overwrite']
        created = 0
        updated = 0
        skipped = 0

        for pkg, category in SEED.items():
            defaults = {'category': category, 'source': 'seed'}
            if overwrite:
                _, was_created = AppCategory.objects.update_or_create(
                    package_name=pkg, defaults=defaults,
                )
                if was_created:
                    created += 1
                else:
                    updated += 1
            else:
                obj, was_created = AppCategory.objects.get_or_create(
                    package_name=pkg, defaults=defaults,
                )
                if was_created:
                    created += 1
                elif obj.source == 'manual':
                    skipped += 1
                else:
                    # Refresh seed rows even without --overwrite so
                    # category corrections in this file propagate.
                    obj.category = category
                    obj.source = 'seed'
                    obj.save(update_fields=['category', 'source', 'updated_at'])
                    updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'Seed complete. created={created} updated={updated} skipped_manual={skipped}'
        ))
