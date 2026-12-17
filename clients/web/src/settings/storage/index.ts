import { CookieService } from "./cookie";
import { LocalStorageService } from "./local-storage";
import { TokenStorage } from "./token-storage";

export class Storage {
    public token: TokenStorage = new TokenStorage();
    public cookie: CookieService = new CookieService();
    public local: LocalStorageService = new LocalStorageService();
}

export const storage = new Storage();
