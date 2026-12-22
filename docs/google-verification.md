# Overenie appky u Google (OAuth, citlivé oprávnenia)

Google projekt `social-manager-514302`. Dôvod: OAuth user cap je 100/100, platí na celý život projektu a nedá sa vynulovať.
Po schválení sa na schválené oprávnenia nevzťahuje.

## Riziko
Pri zamietnutí Google uvádza, že prístup k neschváleným oprávneniam prestane fungovať aj existujúcim používateľom
(https://support.google.com/cloud/answer/13463817). Týka sa to všetkých kanálov pripojených cez tento projekt.
Appka je interná, preto je zamietnutie reálna možnosť. Neodosielať bez výslovného súhlasu Olivera.

## Branding
- App name: Social Manager
- Home page: https://videa.dupie.beauty/about
- Privacy policy: https://videa.dupie.beauty/privacy
- Terms: https://videa.dupie.beauty/terms
- Authorized domain: dupie.beauty (overiť v Search Console účtom, ktorý je Owner alebo Editor projektu)
- Stránky idú z Macu cez tunel: počas kontroly musí byť Mac zapnutý.

## Data Access: zdôvodnenia
**youtube.upload**: Social Manager uploads our own finished videos to the YouTube channel that the owner connected. Uploading is the core function of the tool, and this is the narrowest scope that allows it.

**youtube.readonly**: Used to identify the connected channel and to show statistics of our own channels and videos on the internal dashboard. The upload scope does not allow reading this data.

**youtube.force-ssl**: Used to change the publishing time and details of our own videos, upload captions, manage playlists, and read and answer comments on our videos. The upload and readonly scopes do not allow these actions.

**drive.file** (nie je citlivé): Saves copies of our own finished videos to Google Drive. The tool can access only files it created.

## Ukážkové video (YouTube, Unlisted, po anglicky)
1. Úvodná stránka appky a adresa /about.
2. Pripojenie už pripojeného kanála: celý súhlas Google po anglicky, viditeľný názov appky a v adrese client ID.
3. upload: nahratie videa z appky a to isté video v YouTube Studiu.
4. readonly: prehľad výsledkov kanála v appke.
5. force-ssl: zmena času zverejnenia, playlist, odpoveď na komentár.
V zábere nesmú byť tokeny, client secret ani súkromné údaje.

## Čo treba zosúladiť s pravidlami YouTube
- Komentáre sa v appke uchovávajú bez časového limitu; pravidlá žiadajú do 30 dní zmazať alebo obnoviť.
- Odpojenie kanála v appke zatiaľ neodvolá prístup u Google. Pred overením to nemeniť: pri plnom strope sa kanál nemusí dať pripojiť späť.
