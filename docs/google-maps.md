# Google Maps

1. Console Google Cloud -> créez un projet et activez la facturation (crédit mensuel gratuit disponible).
2. APIs & services -> activez **Maps SDK for Android** (et **Maps SDK for iOS** si vous visez iOS).
3. Identifiants -> créez une clé API.
4. **Restreignez la clé** : restriction d'application Android (nom de paquet `ma.smoothroad.smoothroad_mobile` + empreinte SHA-1 de votre keystore de debug : `keytool -list -v -keystore %USERPROFILE%\.android\debug.keystore -alias androiddebugkey -storepass android`) et restriction d'API (Maps SDK for Android uniquement).
5. Collez la clé dans `.env` (`GOOGLE_MAPS_API_KEY=`), puis lancez `backend\.venv\Scripts\python scripts\configure_android.py`.

La clé n'est écrite que dans `mobile/android/.../AndroidManifest.xml` (ignoré par Git). Ne la commitez jamais. Si la carte reste grise : clé vide ou mal restreinte, SDK non activé, ou facturation absente.
