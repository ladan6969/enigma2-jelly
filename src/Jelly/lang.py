# -*- coding: utf-8 -*-
#
# Jelly – translations. Key = Czech text, values: sk, pl, en, de. Language = setting „Jazyk nabídek“, or the receiver's
# menu language (config.osd.language), English for any other language.
# © 2026 ladan6969. GNU GPL version 2 – see LICENSE.

from __future__ import unicode_literals

LANGS = ('cs', 'sk', 'pl', 'en', 'de')

T = {
	# main menu
	'Pokračovat ve sledování': ('Pokračovať v sledovaní', 'Kontynuuj oglądanie', 'Continue watching', 'Weiterschauen'),
	'Další díly': ('Ďalšie diely', 'Następne odcinki', 'Next up', 'Nächste Folgen'),
	'Nově přidané': ('Novo pridané', 'Ostatnio dodane', 'Recently added', 'Neu hinzugefügt'),
	'Doporučujeme': ('Odporúčame', 'Polecane', 'Recommended', 'Empfohlen'),
	'Živá TV': ('Živá TV', 'Telewizja na żywo', 'Live TV', 'Live-TV'),
	'Oblíbené': ('Obľúbené', 'Ulubione', 'Favourites', 'Favoriten'),
	'Hledat': ('Hľadať', 'Szukaj', 'Search', 'Suchen'),
	'Hledat: %s': ('Hľadať: %s', 'Szukaj: %s', 'Search: %s', 'Suchen: %s'),
	'Přihlášen: ': ('Prihlásený: ', 'Zalogowano: ', 'Signed in: ', 'Angemeldet: '),
	'Servery a účty (přepnout, přidat)': ('Servery a účty (prepnúť, pridať)', 'Serwery i konta (przełącz, dodaj)', 'Servers and accounts (switch, add)', 'Server und Konten (wechseln, hinzufügen)'),
	'Nastavení': ('Nastavenia', 'Ustawienia', 'Settings', 'Einstellungen'),
	'Přihlásit se k serveru Jellyfin': ('Prihlásiť sa k serveru Jellyfin', 'Zaloguj się do serwera Jellyfin', 'Sign in to a Jellyfin server', 'Bei einem Jellyfin-Server anmelden'),
	'\n\nOK = přepnout na jiný uložený server nebo účet': ('\n\nOK = prepnúť na iný uložený server alebo účet', '\n\nOK = przełącz na inny zapisany serwer lub konto', '\n\nOK = switch to another saved server or account', '\n\nOK = zu einem anderen gespeicherten Server oder Konto wechseln'),
	# accounts
	'  (přihlášen)': ('  (prihlásený)', '  (zalogowany)', '  (signed in)', '  (angemeldet)'),
	'\n\nOK = přepnout na tento účet': ('\n\nOK = prepnúť na tento účet', '\n\nOK = przełącz na to konto', '\n\nOK = switch to this account', '\n\nOK = zu diesem Konto wechseln'),
	'Odebrat ze seznamu': ('Odstrániť zo zoznamu', 'Usuń z listy', 'Remove from the list', 'Aus der Liste entfernen'),
	'Přidat server nebo účet': ('Pridať server alebo účet', 'Dodaj serwer lub konto', 'Add a server or account', 'Server oder Konto hinzufügen'),
	'Přihlášení k %s se nepovedlo: %s': ('Prihlásenie k %s sa nepodarilo: %s', 'Logowanie do %s nie powiodło się: %s', 'Signing in to %s failed: %s', 'Anmeldung bei %s fehlgeschlagen: %s'),
	'Účet %s @ %s je odebraný ze seznamu.': ('Účet %s @ %s je odstránený zo zoznamu.', 'Konto %s @ %s zostało usunięte z listy.', 'Account %s @ %s was removed from the list.', 'Konto %s @ %s wurde aus der Liste entfernt.'),
	# login wizard
	'Adresa serveru Jellyfin (např. 192.168.1.10:8096 nebo jelly.example.cz)': ('Adresa servera Jellyfin (napr. 192.168.1.10:8096 alebo jelly.example.sk)', 'Adres serwera Jellyfin (np. 192.168.1.10:8096 lub jelly.example.pl)', 'Jellyfin server address (e.g. 192.168.1.10:8096 or jelly.example.com)', 'Adresse des Jellyfin-Servers (z. B. 192.168.1.10:8096 oder jelly.example.de)'),
	'Na adrese „%s“ server Jellyfin neodpovídá. Zkontrolujte adresu (případně i port, obvykle 8096).': ('Na adrese „%s“ server Jellyfin neodpovedá. Skontrolujte adresu (prípadne aj port, obvykle 8096).', 'Pod adresem „%s” serwer Jellyfin nie odpowiada. Sprawdź adres (ewentualnie port, zwykle 8096).', 'No Jellyfin server answers at "%s". Check the address (and the port, usually 8096).', 'Unter „%s“ antwortet kein Jellyfin-Server. Bitte Adresse prüfen (ggf. auch den Port, meist 8096).'),
	'Uživatel na serveru %s': ('Používateľ na serveri %s', 'Użytkownik na serwerze %s', 'User on server %s', 'Benutzer auf Server %s'),
	'Heslo uživatele %s': ('Heslo používateľa %s', 'Hasło użytkownika %s', 'Password of user %s', 'Passwort von Benutzer %s'),
	'Není nastavena adresa serveru Jellyfin': ('Nie je nastavená adresa servera Jellyfin', 'Nie ustawiono adresu serwera Jellyfin', 'No Jellyfin server address set', 'Keine Jellyfin-Serveradresse eingestellt'),
	'Přihlaste se k serveru Jellyfin (adresa, uživatel, heslo)': ('Prihláste sa k serveru Jellyfin (adresa, používateľ, heslo)', 'Zaloguj się do serwera Jellyfin (adres, użytkownik, hasło)', 'Sign in to a Jellyfin server (address, user, password)', 'Bei einem Jellyfin-Server anmelden (Adresse, Benutzer, Passwort)'),
	'Server Jellyfin neodpovídá: %s': ('Server Jellyfin neodpovedá: %s', 'Serwer Jellyfin nie odpowiada: %s', 'The Jellyfin server does not answer: %s', 'Der Jellyfin-Server antwortet nicht: %s'),
	'Server Jellyfin vrátil chybu %d': ('Server Jellyfin vrátil chybu %d', 'Serwer Jellyfin zwrócił błąd %d', 'The Jellyfin server returned error %d', 'Der Jellyfin-Server meldet Fehler %d'),
	'Špatné jméno nebo heslo.': ('Nesprávne meno alebo heslo.', 'Błędna nazwa użytkownika lub hasło.', 'Wrong user name or password.', 'Falscher Benutzername oder falsches Passwort.'),
	'Server přihlášení odmítl – účet je zakázaný, zamčený po chybných pokusech, nebo má plný počet souběžných zařízení (odhlaste jiné zařízení nebo to zkuste později).': (
		'Server prihlásenie odmietol – účet je zakázaný, zamknutý po chybných pokusoch, alebo má plný počet súbežných zariadení (odhláste iné zariadenie alebo to skúste neskôr).',
		'Serwer odrzucił logowanie – konto jest wyłączone, zablokowane po błędnych próbach lub ma pełną liczbę jednoczesnych urządzeń (wyloguj inne urządzenie lub spróbuj później).',
		'The server refused the sign-in – the account is disabled, locked after failed attempts, or has the maximum number of devices (sign out another device or try later).',
		'Der Server hat die Anmeldung abgelehnt – das Konto ist deaktiviert, nach Fehlversuchen gesperrt oder hat die maximale Anzahl an Geräten (anderes Gerät abmelden oder später versuchen).'),
	'Přihlášení selhalo (HTTP %d)': ('Prihlásenie zlyhalo (HTTP %d)', 'Logowanie nie powiodło się (HTTP %d)', 'Sign-in failed (HTTP %d)', 'Anmeldung fehlgeschlagen (HTTP %d)'),
	'Server nevrátil přihlášení': ('Server nevrátil prihlásenie', 'Serwer nie zwrócił logowania', 'The server returned no sign-in', 'Der Server hat keine Anmeldung zurückgegeben'),
	# library
	'Vše (A–Z)': ('Všetko (A–Z)', 'Wszystko (A–Z)', 'All (A–Z)', 'Alle (A–Z)'),
	'Abecedně (A → AH → AHO…)': ('Abecedne (A → AH → AHO…)', 'Alfabetycznie (A → AH → AHO…)', 'Alphabetically (A → AH → AHO…)', 'Alphabetisch (A → AH → AHO…)'),
	'Rozkoukané': ('Rozpozerané', 'Rozpoczęte', 'In progress', 'Angefangen'),
	'Nezhlédnuté': ('Nepozreté', 'Nieobejrzane', 'Unwatched', 'Ungesehen'),
	'Podle hodnocení': ('Podľa hodnotenia', 'Według oceny', 'By rating', 'Nach Bewertung'),
	'Podle roku': ('Podľa roku', 'Według roku', 'By year', 'Nach Jahr'),
	'Žánry': ('Žánre', 'Gatunki', 'Genres', 'Genres'),
	'(žánry server nenabízí)': ('(server žánre neponúka)', '(serwer nie oferuje gatunków)', '(the server offers no genres)', '(der Server bietet keine Genres an)'),
	'(server zatím nic nedoporučuje)': ('(server zatiaľ nič neodporúča)', '(serwer jeszcze nic nie poleca)', '(the server has no recommendations yet)', '(der Server hat noch keine Empfehlungen)'),
	'(server u titulu herce neuvádí)': ('(server pri titule hercov neuvádza)', '(serwer nie podaje obsady tytułu)', '(the server lists no cast for this title)', '(der Server nennt keine Besetzung)'),
	'(server abecední výběr nepodporuje – použijte „Vše (A–Z)“)': ('(server abecedný výber nepodporuje – použite „Všetko (A–Z)“)', '(serwer nie obsługuje wyboru alfabetycznego – użyj „Wszystko (A–Z)”)', '(the server does not support alphabetical browsing – use "All (A–Z)")', '(der Server unterstützt keine alphabetische Auswahl – „Alle (A–Z)“ verwenden)'),
	'0–9 a ostatní': ('0–9 a ostatné', '0–9 i inne', '0–9 and others', '0–9 und andere'),
	'(nic tu není)': ('(nič tu nie je)', '(nic tu nie ma)', '(nothing here)', '(hier ist nichts)'),
	'Další strana': ('Ďalšia strana', 'Następna strona', 'Next page', 'Nächste Seite'),
	# item menu
	'Označit jako zhlédnuté': ('Označiť ako pozreté', 'Oznacz jako obejrzane', 'Mark as watched', 'Als gesehen markieren'),
	'Označit jako nezhlédnuté': ('Označiť ako nepozreté', 'Oznacz jako nieobejrzane', 'Mark as unwatched', 'Als ungesehen markieren'),
	'Přidat do oblíbených': ('Pridať do obľúbených', 'Dodaj do ulubionych', 'Add to favourites', 'Zu Favoriten hinzufügen'),
	'Odebrat z oblíbených': ('Odstrániť z obľúbených', 'Usuń z ulubionych', 'Remove from favourites', 'Aus Favoriten entfernen'),
	'Přejít na seriál': ('Prejsť na seriál', 'Przejdź do serialu', 'Go to series', 'Zur Serie'),
	'Herci a režie': ('Herci a réžia', 'Obsada i reżyseria', 'Cast and crew', 'Besetzung und Regie'),
	'režie': ('réžia', 'reżyseria', 'director', 'Regie'),
	'scénář': ('scenár', 'scenariusz', 'writer', 'Drehbuch'),
	'produkce': ('produkcia', 'produkcja', 'producer', 'Produktion'),
	'Přehrát jiným přehrávačem…': ('Prehrať iným prehrávačom…', 'Odtwórz innym odtwarzaczem…', 'Play with another player…', 'Mit anderem Player abspielen…'),
	'Přehrát v jiné kvalitě…': ('Prehrať v inej kvalite…', 'Odtwórz w innej jakości…', 'Play in another quality…', 'In anderer Qualität abspielen…'),
	'Přehrát přehrávačem': ('Prehrať prehrávačom', 'Odtwórz odtwarzaczem', 'Play with player', 'Abspielen mit Player'),
	'V přijímači je jen přehrávač 4097. Další (exteplayer3, gstplayer) přidá doplněk ServiceApp.': ('V prijímači je len prehrávač 4097. Ďalšie (exteplayer3, gstplayer) pridá doplnok ServiceApp.', 'W odbiorniku jest tylko odtwarzacz 4097. Kolejne (exteplayer3, gstplayer) doda wtyczka ServiceApp.', 'Only player 4097 is installed. ServiceApp adds more (exteplayer3, gstplayer).', 'Nur Player 4097 ist installiert. Weitere (exteplayer3, gstplayer) bringt das Plugin ServiceApp.'),
	'Kvalita přehrávání': ('Kvalita prehrávania', 'Jakość odtwarzania', 'Playback quality', 'Wiedergabequalität'),
	'Originál (bez překódování)': ('Originál (bez prekódovania)', 'Oryginał (bez transkodowania)', 'Original (no transcoding)', 'Original (ohne Transkodierung)'),
	'%s – vyberte verzi': ('%s – vyberte verziu', '%s – wybierz wersję', '%s – choose a version', '%s – Version wählen'),
	'Vyberte verzi': ('Vyberte verziu', 'Wybierz wersję', 'Choose a version', 'Version wählen'),
	'Titul teď nejde přehrát (%s)': ('Titul teraz nejde prehrať (%s)', 'Tego tytułu nie można teraz odtworzyć (%s)', 'This title cannot be played now (%s)', 'Der Titel kann jetzt nicht abgespielt werden (%s)'),
	'Titul nemá žádnou verzi k přehrání': ('Titul nemá žiadnu verziu na prehranie', 'Tytuł nie ma wersji do odtworzenia', 'The title has no playable version', 'Der Titel hat keine abspielbare Version'),
	'Pokračovat od %s': ('Pokračovať od %s', 'Kontynuuj od %s', 'Resume from %s', 'Fortsetzen ab %s'),
	'Přehrát od začátku': ('Prehrať od začiatku', 'Odtwórz od początku', 'Play from the beginning', 'Von Anfang an abspielen'),
	# live TV
	'Program kanálu': ('Program kanála', 'Program kanału', 'Channel guide', 'Programm des Senders'),
	'Kanál teď nejde přehrát': ('Kanál teraz nejde prehrať', 'Kanału nie można teraz odtworzyć', 'The channel cannot be played now', 'Der Sender kann jetzt nicht abgespielt werden'),
	'Živě': ('Naživo', 'Na żywo', 'Live', 'Live'),
	'Přidat kanály do seznamu kanálů přijímače (bouquet + EPG, nahrávání)': ('Pridať kanály do zoznamu kanálov prijímača (bouquet + EPG, nahrávanie)', 'Dodaj kanały do listy kanałów odbiornika (bukiet + EPG, nagrywanie)', 'Add the channels to the receiver channel list (bouquet + EPG, recording)', 'Sender in die Senderliste des Receivers aufnehmen (Bouquet + EPG, Aufnahme)'),
	'Kanály se objeví v běžném seznamu kanálů přijímače i s EPG. Nahrávání (REC, z EPG) pak řeší přijímač sám.': ('Kanály sa objavia v bežnom zozname kanálov prijímača aj s EPG. Nahrávanie (REC, z EPG) potom rieši prijímač sám.', 'Kanały pojawią się na zwykłej liście kanałów odbiornika razem z EPG. Nagrywanie (REC, z EPG) obsłuży sam odbiornik.', 'The channels appear in the normal channel list with EPG. Recording (REC, from the EPG) is then done by the receiver itself.', 'Die Sender erscheinen in der normalen Senderliste mit EPG. Aufnahmen (REC, aus dem EPG) erledigt dann der Receiver selbst.'),
	'Aktualizovat kanály a EPG v seznamu kanálů přijímače': ('Aktualizovať kanály a EPG v zozname kanálov prijímača', 'Aktualizuj kanały i EPG na liście kanałów odbiornika', 'Update the channels and EPG in the receiver channel list', 'Sender und EPG in der Senderliste aktualisieren'),
	'Odebrat kanály ze seznamu kanálů přijímače': ('Odstrániť kanály zo zoznamu kanálov prijímača', 'Usuń kanały z listy kanałów odbiornika', 'Remove the channels from the receiver channel list', 'Sender aus der Senderliste entfernen'),
	'Bouquet se nepodařilo %s: %s': ('Bouquet sa nepodarilo %s: %s', 'Nie udało się %s bukietu: %s', 'Could not %s the bouquet: %s', 'Bouquet konnte nicht %s werden: %s'),
	'vytvořit': ('vytvoriť', 'utworzyć', 'create', 'erstellt'),
	'odebrat': ('odstrániť', 'usunąć', 'remove', 'entfernt'),
	'Bouquet se nepodařilo vytvořit – server živou TV nevrátil (je účet přihlášený a má server zapnutou živou TV?).': ('Bouquet sa nepodarilo vytvoriť – server živú TV nevrátil (je účet prihlásený a má server zapnutú živú TV?).', 'Nie udało się utworzyć bukietu – serwer nie zwrócił telewizji na żywo (czy konto jest zalogowane i serwer ma włączoną TV na żywo?).', 'Could not create the bouquet – the server returned no live TV (is the account signed in and live TV enabled on the server?).', 'Bouquet konnte nicht erstellt werden – der Server liefert kein Live-TV (ist das Konto angemeldet und Live-TV auf dem Server aktiviert?).'),
	'Bouquet „%s“ je vytvořený: %d kanálů v seznamu kanálů přijímače.\nEPG se doplní na pozadí do pár minut.\n\nNahrávání (REC, časovač z EPG) obstará přijímač – místo uložení nastavíte v Menu → Nastavení → Nahrávání a přehrávání. Pauza živého vysílání funguje, dokud ji server Jellyfin udrží.': (
		'Bouquet „%s“ je vytvorený: %d kanálov v zozname kanálov prijímača.\nEPG sa doplní na pozadí do pár minút.\n\nNahrávanie (REC, časovač z EPG) zabezpečí prijímač – miesto uloženia nastavíte v Menu → Nastavenia → Nahrávanie a prehrávanie. Pauza živého vysielania funguje, kým ju server Jellyfin udrží.',
		'Bukiet „%s” został utworzony: %d kanałów na liście kanałów odbiornika.\nEPG uzupełni się w tle w ciągu kilku minut.\n\nNagrywanie (REC, timer z EPG) obsłuży odbiornik – miejsce zapisu ustawisz w Menu → Ustawienia → Nagrywanie i odtwarzanie. Pauza na żywo działa, dopóki serwer Jellyfin ją utrzyma.',
		'Bouquet "%s" created: %d channels in the receiver channel list.\nThe EPG is filled in the background within a few minutes.\n\nRecording (REC, timer from the EPG) is done by the receiver – set the storage place in Menu → Setup → Recording and playback. Pausing live TV works as long as the Jellyfin server keeps the stream.',
		'Bouquet „%s“ wurde erstellt: %d Sender in der Senderliste.\nDas EPG wird in den nächsten Minuten im Hintergrund ergänzt.\n\nAufnahmen (REC, Timer aus dem EPG) erledigt der Receiver – den Speicherort in Menü → Einstellungen → Aufnahme und Wiedergabe festlegen. Live-Pause funktioniert, solange der Jellyfin-Server den Stream hält.'),
	'Bouquet „%s“ je odebraný ze seznamu kanálů přijímače.': ('Bouquet „%s“ je odstránený zo zoznamu kanálov prijímača.', 'Bukiet „%s” został usunięty z listy kanałów odbiornika.', 'Bouquet "%s" was removed from the receiver channel list.', 'Bouquet „%s“ wurde aus der Senderliste entfernt.'),
	'Bouquet „%s“ se nepodařilo odebrat.': ('Bouquet „%s“ sa nepodarilo odstrániť.', 'Nie udało się usunąć bukietu „%s”.', 'Could not remove bouquet "%s".', 'Bouquet „%s“ konnte nicht entfernt werden.'),
	'Bouquet „%s“ je aktualizovaný: %d kanálů. EPG se obnoví na pozadí.': ('Bouquet „%s“ je aktualizovaný: %d kanálov. EPG sa obnoví na pozadí.', 'Bukiet „%s” zaktualizowany: %d kanałów. EPG odświeży się w tle.', 'Bouquet "%s" updated: %d channels. The EPG is refreshed in the background.', 'Bouquet „%s“ aktualisiert: %d Sender. Das EPG wird im Hintergrund erneuert.'),
	# browser + player
	'Načítám…': ('Načítavam…', 'Wczytywanie…', 'Loading…', 'Wird geladen…'),
	'OK = otevřít   MENU = možnosti   MODRÁ = Nastavení   EXIT = zpět': ('OK = otvoriť   MENU = možnosti   MODRÁ = Nastavenia   EXIT = späť', 'OK = otwórz   MENU = opcje   NIEBIESKI = Ustawienia   EXIT = wstecz', 'OK = open   MENU = options   BLUE = Settings   EXIT = back', 'OK = öffnen   MENU = Optionen   BLAU = Einstellungen   EXIT = zurück'),
	'Uložit': ('Uložiť', 'Zapisz', 'Save', 'Speichern'),
	'Zrušit': ('Zrušiť', 'Anuluj', 'Cancel', 'Abbrechen'),
	'ano': ('áno', 'tak', 'yes', 'ja'),
	'ne': ('nie', 'nie', 'no', 'nein'),
	'◄ ► změnit': ('◄ ► zmeniť', '◄ ► zmień', '◄ ► change', '◄ ► ändern'),
	'Další díl': ('Ďalší diel', 'Następny odcinek', 'Next episode', 'Nächste Folge'),
	'Další díl: OK nebo zelená': ('Ďalší diel: OK alebo zelené', 'Następny odcinek: OK lub zielony', 'Next episode: OK or green', 'Nächste Folge: OK oder Grün'),
	'Načítám další díl…': ('Načítavam ďalší diel…', 'Wczytywanie następnego odcinka…', 'Loading the next episode…', 'Nächste Folge wird geladen…'),
	'Titulky ze serveru: zapnout': ('Titulky zo servera: zapnúť', 'Napisy z serwera: włącz', 'Subtitles from the server: on', 'Untertitel vom Server: ein'),
	'Titulky ze serveru: vypnout': ('Titulky zo servera: vypnúť', 'Napisy z serwera: wyłącz', 'Subtitles from the server: off', 'Untertitel vom Server: aus'),
	'Zvuková stopa…': ('Zvuková stopa…', 'Ścieżka dźwiękowa…', 'Audio track…', 'Tonspur…'),
	'Přehrávač: %s': ('Prehrávač: %s', 'Odtwarzacz: %s', 'Player: %s', 'Player: %s'),
	'Ukončit přehrávání': ('Ukončiť prehrávanie', 'Zakończ odtwarzanie', 'Stop playback', 'Wiedergabe beenden'),
	# settings
	'Název zařízení na serveru': ('Názov zariadenia na serveri', 'Nazwa urządzenia na serwerze', 'Device name on the server', 'Gerätename auf dem Server'),
	'Počet položek na stránku': ('Počet položiek na stranu', 'Liczba pozycji na stronę', 'Items per page', 'Einträge pro Seite'),
	'Při více verzích nabídnout výběr': ('Pri viacerých verziách ponúknuť výber', 'Przy wielu wersjach zaproponuj wybór', 'Offer a choice when there are more versions', 'Bei mehreren Versionen Auswahl anbieten'),
	'Po dílu seriálu pustit další díl': ('Po diele seriálu pustiť ďalší diel', 'Po odcinku odtwórz następny', 'Play the next episode automatically', 'Nächste Folge automatisch abspielen'),
	'Nabídnout pokračování od uložené pozice': ('Ponúknuť pokračovanie od uloženej pozície', 'Proponuj wznowienie od zapisanej pozycji', 'Offer to resume from the saved position', 'Fortsetzen ab gespeicherter Position anbieten'),
	'Jazyk zvuku a titulků': ('Jazyk zvuku a titulkov', 'Język dźwięku i napisów', 'Audio and subtitle language', 'Sprache für Ton und Untertitel'),
	'Zapnout titulky automaticky': ('Zapnúť titulky automaticky', 'Włączaj napisy automatycznie', 'Turn subtitles on automatically', 'Untertitel automatisch einschalten'),
	'Když chybí dabing': ('Keď chýba dabing', 'Gdy brak dubbingu', 'When there is no dubbing', 'Wenn keine Synchronisation'),
	'Vždy': ('Vždy', 'Zawsze', 'Always', 'Immer'),
	'Nikdy': ('Nikdy', 'Nigdy', 'Never', 'Nie'),
	'Přehrávač': ('Prehrávač', 'Odtwarzacz', 'Player', 'Player'),
	'Jazyk nabídek': ('Jazyk ponúk', 'Język menu', 'Menu language', 'Menüsprache'),
	'Zobrazit v hlavním menu': ('Zobraziť v hlavnom menu', 'Pokaż w menu głównym', 'Show in the main menu', 'Im Hauptmenü anzeigen'),
	'Zobrazit v menu rozšíření (modré tlačítko)': ('Zobraziť v menu rozšírení (modré tlačidlo)', 'Pokaż w menu rozszerzeń (niebieski przycisk)', 'Show in the extensions menu (blue button)', 'Im Erweiterungsmenü anzeigen (blaue Taste)'),
	'Jellyfin – filmy, seriály a živá TV z vašeho serveru': ('Jellyfin – filmy, seriály a živá TV z vášho servera', 'Jellyfin – filmy, seriale i TV na żywo z Twojego serwera', 'Jellyfin – films, series and live TV from your server', 'Jellyfin – Filme, Serien und Live-TV von deinem Server'),
	'Podle přijímače': ('Podľa prijímača', 'Jak w odbiorniku', 'As the receiver', 'Wie der Receiver'),
	'Překódování podle formátu videa (při kvalitě Originál)': ('Prekódovanie podľa formátu videa (pri kvalite Originál)', 'Transkodowanie według formatu wideo (przy jakości Oryginał)', 'Transcoding by video format (with quality Original)', 'Transkodierung nach Videoformat (bei Qualität Original)'),
	'H.265 / HEVC – vždy překódovat': ('H.265 / HEVC – vždy prekódovať', 'H.265 / HEVC – zawsze transkoduj', 'H.265 / HEVC – always transcode', 'H.265 / HEVC – immer transkodieren'),
	'H.265 / HEVC jen 10bit (HDR) – překódovat': ('H.265 / HEVC len 10bit (HDR) – prekódovať', 'H.265 / HEVC tylko 10 bit (HDR) – transkoduj', 'H.265 / HEVC 10-bit only (HDR) – transcode', 'H.265 / HEVC nur 10 Bit (HDR) – transkodieren'),
	'AV1 – vždy překódovat': ('AV1 – vždy prekódovať', 'AV1 – zawsze transkoduj', 'AV1 – always transcode', 'AV1 – immer transkodieren'),
	'VP9 – vždy překódovat': ('VP9 – vždy prekódovať', 'VP9 – zawsze transkoduj', 'VP9 – always transcode', 'VP9 – immer transkodieren'),
	'MPEG-2 – vždy překódovat': ('MPEG-2 – vždy prekódovať', 'MPEG-2 – zawsze transkoduj', 'MPEG-2 – always transcode', 'MPEG-2 – immer transkodieren'),
	'MPEG-4 (Xvid, DivX) – vždy překódovat': ('MPEG-4 (Xvid, DivX) – vždy prekódovať', 'MPEG-4 (Xvid, DivX) – zawsze transkoduj', 'MPEG-4 (Xvid, DivX) – always transcode', 'MPEG-4 (Xvid, DivX) – immer transkodieren'),
	'MS MPEG-4 (DivX 3) – vždy překódovat': ('MS MPEG-4 (DivX 3) – vždy prekódovať', 'MS MPEG-4 (DivX 3) – zawsze transkoduj', 'MS MPEG-4 (DivX 3) – always transcode', 'MS MPEG-4 (DivX 3) – immer transkodieren'),
	'VC-1 – vždy překódovat': ('VC-1 – vždy prekódovať', 'VC-1 – zawsze transkoduj', 'VC-1 – always transcode', 'VC-1 – immer transkodieren'),
	'Živá TV v seznamu kanálů přijímače': ('Živá TV v zozname kanálov prijímača', 'TV na żywo na liście kanałów odbiornika', 'Live TV in the receiver channel list', 'Live-TV in der Senderliste des Receivers'),
	'Kanály živé TV jako bouquet': ('Kanály živej TV ako bouquet', 'Kanały TV na żywo jako bukiet', 'Live TV channels as a bouquet', 'Live-TV-Sender als Bouquet'),
	'EPG na kolik dní': ('EPG na koľko dní', 'EPG na ile dni', 'EPG days', 'EPG für wie viele Tage'),
	'Loga kanálů (picony)': ('Logá kanálov (picony)', 'Loga kanałów (picony)', 'Channel logos (picons)', 'Senderlogos (Picons)'),
	'Přehrávač kanálů v bouquetu': ('Prehrávač kanálov v bouquete', 'Odtwarzacz kanałów w bukiecie', 'Player for bouquet channels', 'Player für Bouquet-Sender'),
	'%s – Nastavení': ('%s – Nastavenia', '%s – Ustawienia', '%s – Settings', '%s – Einstellungen'),
}

_cur = [None]


def code():
	if _cur[0]:
		return _cur[0]
	c = 'en'
	try:
		from Components.config import config
		v = getattr(config.plugins, 'jelly', None)
		v = v.ui_lang.value if v is not None and hasattr(v, 'ui_lang') else 'auto'
		if v and v != 'auto':
			c = v
		else:
			c = (config.osd.language.value or 'en')[:2].lower()
	except Exception:
		import os
		c = (os.environ.get('JELLY_LANG') or os.environ.get('LANG') or 'cs')[:2].lower()
	_cur[0] = c if c in LANGS else 'en'
	return _cur[0]


def reset():
	_cur[0] = None


def _(text):
	if isinstance(text, bytes):          # Python 2 str literal from a module without unicode_literals
		text = text.decode('utf-8')
	c = code()
	if c == 'cs':
		return text
	t = T.get(text)
	if not t:
		return text
	return t[LANGS.index(c) - 1]
