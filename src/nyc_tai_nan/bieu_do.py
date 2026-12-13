"""Ve bieu do ket qua tu so lieu cua TongHopThoiTiet."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path

import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from .cau_hinh import CauHinh
from .lop_co_so import (BangRongError, CauHinhError, CotToanThieuError,
                        LoiDuAnError, ThieuCotError)
from .phan_tich import TongHopThoiTiet


class BieuDoCoSo(ABC):
    """Lop truu tuong: chua cac thao tac chung, lop con cai de `ve` de chon noi dung can ve.

    Tham so:
        tong_hop: doi tuong cung cap so lieu, de bieu do va tom_tat.json cung mot nguon so.
        cau_hinh: muc `bieu_do` cua cau_hinh.yaml (dpi, kich thuoc, ten tep, mau, nhan,
            phong_cach, thu_tu_nhom, thu_tu_gia_tri).
    """

    ma: str = ""
    COT_NHOM = "nhom"
    COT_CHENH = "chenh_phan_tram"
    COT_SO_GIO = "so_gio_quan_sat"

    def __init__(self, tong_hop: TongHopThoiTiet, cau_hinh: Mapping) -> None:
        self.tong_hop = tong_hop
        self.cau_hinh = cau_hinh

    @property
    def ten_tep(self) -> str:
        """Ten tep png cua bieu do nay, lay tu cau_hinh theo `ma`."""
        return str(self._lay("ten_tep", self.ma))

    @staticmethod
    def dinh_dang_phan_tram(gia_tri: float) -> str:
        """Dinh dang so thanh chuoi co dau, lay hai chu so thap phan, vi du +12.50% """
        return "" if pd.isna(gia_tri) else f"{gia_tri:+.2f}%"

    @staticmethod
    def dinh_dang_so(gia_tri: float) -> str:
        """Dinh dang so nguyen kieu Viet Nam, dau cham ngan cach hang nghin vi du 1.234.567."""
        return f"{gia_tri:,.0f}".replace(",", ".")

    @abstractmethod
    def ve(self) -> Figure:
        """Ve hinh voi day du nhan truc, don vi va chu giai.

        Tra ve:
            Doi tuong Figure chua ghi ra tep.
        """

    def luu(self, thu_muc_ra: str | Path) -> Path:
        """Ve hinh va ghi ra tep png trong thu_muc_ra.

        Tham so:
            thu_muc_ra: thu muc ghi tep, duoc tao neu chua co.

        Tra ve:
            Duong dan tep png da ghi.

        Ngoai le:
            CauHinhError: khi thieu muc cau hinh cua bieu do.
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)
        tep = thu_muc / self.ten_tep
        hinh = self.ve()
        hinh.savefig(tep, dpi=int(self._lay("dpi")), bbox_inches="tight")
        return tep

    def _lay(self, *khoa: str) -> object:
        """Lay mot gia tri trong cau_hinh.yaml (dang long nhau); thieu khoa thi CauHinhError."""
        gia_tri = self.cau_hinh
        try:
            for ten in khoa:
                gia_tri = gia_tri[ten]
        except (KeyError, TypeError) as loi:
            raise CauHinhError(f"khoa khong co trong cau_hinh.yaml: bieu_do.{'.'.join(khoa)}") from loi
        return gia_tri

    def _nhan(self, gia_tri: str) -> str:
        """Nhan hien thi cua mot gia tri; khong co trong cau hinh thi giu nguyen gia tri."""
        return str(self._lay("nhan").get(gia_tri, gia_tri))

    def _mau_chu(self, khoa: str) -> str:
        """Mau trong muc `phong_cach`: nen, tieu_de, chu, chu_phu, luoi hoac duong_chuan."""
        return str(self._lay("phong_cach", khoa))

    @staticmethod
    def _chuyen_thanh_so(gia_tri: object) -> float:
        """Doi gia tri thanh so thuc; gia tri thieu (NaN, None, NA) thanh NaN."""
        if pd.isna(gia_tri):
            return float("nan")
        return float(gia_tri)

    def _cac_nhom(self) -> list[str]:
        """Tat ca cac nhom thoi tiet theo thu tu cau hinh, ke ca nhom khong co so lieu."""
        return [str(nhom) for nhom in self._lay("thu_tu_nhom")]

    def _so_gio_theo_nhom(self) -> dict[str, float]:
        """So quan-gio quan sat moi nhom.
        Nhom khong co o hop le duoc gan so quan-gio bang 0.
        Ket qua dung cho cac bieu do can thong tin so quan sat.

        Tra ve:
            Tu dien nhom thoi tiet -> so quan-gio quan sat.

        Ngoai le:
            ThieuCotError: khi bang so gio thieu cot can thiet.
        """
        bang = self.tong_hop.dem_so_gio_du_dieu_kien()
        self._kiem_tra_bang(bang, [self.COT_NHOM, self.COT_SO_GIO])
        tong = bang.groupby(self.COT_NHOM)[self.COT_SO_GIO].sum()
        return {nhom: float(tong.get(nhom, 0)) for nhom in self._cac_nhom()}

    def _tao_hinh(self) -> tuple[Figure, Axes]:
        """Tao Figure va truc: kich thuoc, tieu de, luoi, mau nen va mau chu theo cau hinh."""
        rong, cao = self._lay("kich_thuoc", self.ma)
        hinh = Figure(figsize=(rong, cao), facecolor=self._mau_chu("nen"))
        truc = hinh.subplots()
        truc.set_facecolor(self._mau_chu("nen"))  # thiet lap mau nen
        truc.set_title(str(self._lay("tieu_de", self.ma)),  # dinh dang tieu de
                            color=self._mau_chu("tieu_de"),
                            fontsize=16, fontweight="bold", pad=18)
        truc.grid(axis="y", color=self._mau_chu("luoi"), linewidth=0.8)
        truc.set_axisbelow(True)
        truc.margins(y=0.12)
        truc.tick_params(colors=self._mau_chu("chu"), labelsize=11)   # dinh dang vach chia
        for ten, canh in truc.spines.items():
            canh.set_visible(ten in ("left", "bottom"))
            canh.set_color(self._mau_chu("chu_phu"))
        return hinh, truc

    def _dat_nhan_truc(self, truc: Axes, khoa_x: str, khoa_y: str) -> None:
        """Dat nhan truc x, y theo cac khoa trong `nhan_truc`, mau chu theo phong cach."""
        truc.set_xlabel(str(self._lay("nhan_truc", khoa_x)), color=self._mau_chu("chu"),
                        fontsize=12, fontweight="medium", labelpad=10)
        truc.set_ylabel(str(self._lay("nhan_truc", khoa_y)), color=self._mau_chu("chu"),
                        fontsize=12, fontweight="medium", labelpad=10)

    def _tao_chu_giai(self, truc: Axes) -> None:
        """Dung chu giai nhom thoi tiet, nen va mau chu theo phong cach."""
        chu_giai = truc.legend(title=str(self._lay("nhan_truc", "nhom_thoi_tiet")),
                                loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0)
        chu_giai.get_frame().set_facecolor(self._mau_chu("nen"))
        chu_giai.get_frame().set_edgecolor(self._mau_chu("luoi"))
        chu_giai.get_title().set_color(self._mau_chu("chu"))
        for dong in chu_giai.get_texts():
            dong.set_color(self._mau_chu("chu"))

    def _kiem_tra_bang(self, bang: pd.DataFrame, cac_cot: list[str]) -> None:
        """Kiem tra du cot. Bang co du cot nhung 0 dong la hop le: moi o da bi loai."""
        thieu = [cot for cot in cac_cot if cot not in bang.columns]
        if thieu:
            raise ThieuCotError(f"Bieu do {self.ma} thieu cot: {thieu}")

    def _ghi_khong_du(self, truc: Axes, vi_tri: float, doi_len: int = 6) -> None:
        """Ghi chu `n/a` doc tai vi_tri tren duong 0 cho cot khong co so lieu."""
        truc.annotate("n/a", (vi_tri, 0), xytext=(0, doi_len),
                      textcoords="offset points", ha="center", va="bottom",
                      rotation=90, fontsize=10, color=self._mau_chu("chu_phu"))

    def _ghi_chu_khong_o_nao_du_dieu_kien(self, truc: Axes,
                                          gioi_han_y: tuple[float, float]) -> None:
        """Ghi mot dong phia tren hinh va dat truc tung co dinh khi khong nhom nao co du lieu."""
        chu = self._lay("nhan_truc", "khong_o_nao_du_dieu_kien")
        truc.set_ylim(*gioi_han_y)
        truc.text(0.5, 0.75, chu, transform=truc.transAxes, ha="center", va="center",
                  fontsize=12, color=self._mau_chu("chu_phu"))

    def _ve_cot_tong_quat(self, truc: Axes, bang: pd.DataFrame) -> int:
        """Ve mot cot chenh lech cho moi nhom thoi tiet.

        Thu tu nhom lay tu cau hinh. Nhan truc x ghi them so quan-gio du dieu kien so sanh
        cua tung nhom, kem don vi. Nhom khong co so lieu van giu vi tri va duoc ghi chu
        khong du du lieu.

        Tham so:
            truc: truc dung de ve cac cot.
            bang: bang ket qua co cac cot nhom va chenh_phan_tram; moi nhom co toi da mot dong.

        Tra ve:
            So nhom co gia tri chenh lech khong bi thieu.
        """
        so_gio = self._so_gio_theo_nhom()
        cac_nhom = self._cac_nhom()
        nhan_x = []
        so_co_du_lieu = 0
        for vi_tri, nhom in enumerate(cac_nhom):
            dong = bang[bang[self.COT_NHOM] == nhom]
            if dong.empty:
                chenh = float("nan")
            else:
                chenh = self._chuyen_thanh_so(dong[self.COT_CHENH].iloc[0])
            thanh = truc.bar(vi_tri, chenh, color=self._lay("mau", nhom), label=self._nhan(nhom))
            if pd.isna(chenh):
                self._ghi_khong_du(truc, vi_tri)
            else:
                truc.bar_label(thanh, labels=[self.dinh_dang_phan_tram(chenh)],
                               color=self._mau_chu("chu"))
                so_co_du_lieu += 1
            nhan_x.append(f"{self._nhan(nhom)}\n(n = {self.dinh_dang_so(so_gio[nhom])} "
                          f"{self._lay('nhan_truc', 'don_vi_quan_sat')})")
        truc.set_xticks(range(len(cac_nhom)), nhan_x)
        truc.set_xlim(-0.5, len(cac_nhom) - 0.5)
        return so_co_du_lieu

    def _ve_cot_nhom(self, truc: Axes, bang: pd.DataFrame, cot_phan_tach: str) -> int:
        """Ve cac cum cot chenh lech theo mot cot phan tach.

        Moi gia tri phan tach tao thanh mot cum; trong moi cum, moi nhom thoi tiet co mot cot.
        Thu tu cac nhom va cac cum lay tu cau hinh (khong lay tu bang), nen to hop khong co
        so lieu van co cho tren truc va duoc ghi chu khong du du lieu.

        Tham so:
            truc: truc dung de ve cac cum cot.
            bang: bang ket qua co cac cot nhom, chenh_phan_tram va cot_phan_tach;
                moi cap (nhom, gia tri phan tach) co toi da mot dong.
            cot_phan_tach: ten cot dung de chia cac cum; cau hinh phai co thu tu gia tri
                (`thu_tu_gia_tri`) cua cot nay.

        Tra ve:
            So cot co gia tri chenh lech khong bi thieu.
        """
        cac_nhom = self._cac_nhom()
        cac_gia_tri = [str(v) for v in self._lay("thu_tu_gia_tri", cot_phan_tach)]
        so_nhom = len(cac_nhom)
        do_rong_cot = 0.8 / so_nhom
        vi_tri_giua = (so_nhom - 1) / 2
        co_du_lieu = [False] * len(cac_gia_tri)
        so_co_du_lieu = 0
        for chi_so_nhom, nhom in enumerate(cac_nhom):
            bang_nhom = bang[bang[self.COT_NHOM] == nhom]
            # Cot cua nhom nay lech sang trai hoac phai so voi tam cum.
            do_lech = (chi_so_nhom - vi_tri_giua) * do_rong_cot
            vi_tri = []
            cac_chenh = []
            for chi_so_cum, gia_tri_tach in enumerate(cac_gia_tri):
                vi_tri.append(chi_so_cum + do_lech)
                dong = bang_nhom[bang_nhom[cot_phan_tach] == gia_tri_tach]
                if dong.empty:
                    cac_chenh.append(float("nan"))
                else:
                    cac_chenh.append(self._chuyen_thanh_so(dong[self.COT_CHENH].iloc[0]))
            thanh = truc.bar(vi_tri, cac_chenh, width=do_rong_cot, color=self._lay("mau", nhom),
                             label=self._nhan(nhom))
            truc.bar_label(thanh, labels=[self.dinh_dang_phan_tram(v) for v in cac_chenh],
                           color=self._mau_chu("chu"))
            for chi_so_cum in range(len(cac_chenh)):
                if pd.isna(cac_chenh[chi_so_cum]):
                    self._ghi_khong_du(truc, vi_tri[chi_so_cum])
                else:
                    co_du_lieu[chi_so_cum] = True
                    so_co_du_lieu += 1
        nhan_x = []
        for chi_so_cum, gia_tri_tach in enumerate(cac_gia_tri):
            nhan = self._nhan(gia_tri_tach)
            if not co_du_lieu[chi_so_cum]:
                nhan = f"{nhan}\n(n/a)"
            nhan_x.append(nhan)
        truc.set_xticks(range(len(cac_gia_tri)), nhan_x)
        truc.set_xlim(-0.5, len(cac_gia_tri) - 0.5)
        return so_co_du_lieu

    def _ve_chenh_lech(self, cot_phan_tach: str | None) -> Figure:
        """Tao bieu do chenh lech tu ket qua phan tich.

        Lay so lieu tu doi tuong tong hop, ve cac cot roi bo sung duong moc 0%, nhan truc
        va chu giai.

        Tham so:
            cot_phan_tach: ten cot phan tach ket qua. Neu la None, ve ket qua chung theo
                nhom thoi tiet; neu co ten cot (khung_gio, loai_ngay), ve tung cum theo
                gia tri cua cot do. Cot phai thuoc pham vi bo phan tich ho tro va co
                `thu_tu_gia_tri`, nhan truc tuong ung trong cau hinh.

        Tra ve:
            Doi tuong Figure chua luu ra tep.

        Ngoai le:
            ThieuCotError: khi bang ket qua thieu cot can ve.
            CauHinhError: khi thieu cau hinh can thiet.
        """
        theo = []
        if cot_phan_tach is not None:
            theo.append(cot_phan_tach)
        bang = self.tong_hop.tinh_chenh_lech_so_voi_gio_kho(theo)
        self._kiem_tra_bang(bang, [self.COT_NHOM, self.COT_CHENH, *theo])
        hinh, truc = self._tao_hinh()
        if cot_phan_tach is None:
            so_co_du_lieu = self._ve_cot_tong_quat(truc, bang)
            khoa_x = "nhom_thoi_tiet"
        else:
            so_co_du_lieu = self._ve_cot_nhom(truc, bang, cot_phan_tach)
            khoa_x = cot_phan_tach
        if so_co_du_lieu == 0:
            self._ghi_chu_khong_o_nao_du_dieu_kien(truc, (-1.0, 1.0))
        truc.axhline(0, color=self._mau_chu("duong_chuan"), linewidth=1.2,
                     label=str(self._lay("nhan_truc", "moc_gio_kho")))
        self._dat_nhan_truc(truc, khoa_x, "chenh_phan_tram")
        self._tao_chu_giai(truc)
        hinh.tight_layout()
        return hinh

    def _ve_thuong_vong(self, cot_chi_tieu: str) -> Figure:
        """Ve chi tieu thuong vong theo nhom thoi tiet, ke ca gio kho.
        Su dung thong ke mo ta tren tat ca cac vu trong tung nhom,
        khong loc theo nguong quan-gio cua phep doi chieu tan suat.
        Nhan n la tong so vu. Gia tri thieu hien thi n/a, khac voi 0.

        Tham so:
            cot_chi_tieu: ten cot chi tieu thuong vong trong bang tong hop.
                Nhan truc tung tuong ung duoc lay tu cau hinh.

        Tra ve:
            Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang dau vao hoac bang tong hop thieu cot.
            CauHinhError: khi thieu cau hinh can ve.
        """
        bang = self.tong_hop.thong_ke_theo_nhom(["nhom"])
        self._kiem_tra_bang(bang, [self.COT_NHOM, "tong_so_vu", cot_chi_tieu])

        hinh, truc = self._tao_hinh()
        cac_nhom = [self.tong_hop.nhom_goc] + self._cac_nhom()
        nhan_x = []
        cac_gia_tri = []
        don_vi = self._lay("nhan_truc", "don_vi_so_vu")

        for vi_tri, nhom in enumerate(cac_nhom):
            dong = bang[bang[self.COT_NHOM] == nhom]
            if dong.empty:
                so_vu = 0
                gia_tri = float("nan")
            else:
                so_vu = int(dong["tong_so_vu"].iloc[0])
                gia_tri = self._chuyen_thanh_so(dong[cot_chi_tieu].iloc[0])
            thanh = truc.bar(vi_tri, gia_tri, color=self._lay("mau", nhom), label=self._nhan(nhom))
            if pd.isna(gia_tri):
                self._ghi_khong_du(truc, vi_tri)
            else:
                truc.bar_label(thanh, labels=[f"{gia_tri:.2f}"], padding=3,
                               color=self._mau_chu("chu"))
                cac_gia_tri.append(gia_tri)
            nhan_x.append(f"{self._nhan(nhom)}\n(n = {self.dinh_dang_so(so_vu)} {don_vi})")

        truc.set_xticks(range(len(cac_nhom)), nhan_x)
        truc.set_xlim(-0.5, len(cac_nhom) - 0.5)
        lon_nhat = max(cac_gia_tri, default=0)
        truc.set_ylim(0, lon_nhat * 1.2 if lon_nhat > 0 else 1)
        if not cac_gia_tri:
            truc.text(0.5, 0.75, self._lay("nhan_truc", "khong_du_thuong_vong"),
                      transform=truc.transAxes, ha="center", va="center",
                      fontsize=12, color=self._mau_chu("chu_phu"))
        self._dat_nhan_truc(truc, "nhom_thoi_tiet", cot_chi_tieu)
        self._tao_chu_giai(truc)
        hinh.tight_layout()
        return hinh


class BieuDoChenhLechThoiTiet(BieuDoCoSo):
    """Bieu do chenh lech chung cua cac nhom thoi tiet so voi gio kho."""

    ma = "chenh_lech_thoi_tiet"

    def ve(self) -> Figure:
        """Ve cot chenh lech chung cua tung nhom, duong chuan 0 phan tram la gio kho.

        Tra ve:
            Doi tuong Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        return self._ve_chenh_lech(None)


class BieuDoTheoKhungGio(BieuDoCoSo):
    """Bieu do chenh lech cua cac nhom thoi tiet theo khung gio."""

    ma = "theo_khung_gio"

    def ve(self) -> Figure:
        """Ve cac cum cot chenh lech theo khung gio (ban ngay, chieu toi - dem).

        Tra ve:
            Doi tuong Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        return self._ve_chenh_lech("khung_gio")


class BieuDoTheoLoaiNgay(BieuDoCoSo):
    """Bieu do chenh lech cua cac nhom thoi tiet theo loai ngay."""

    ma = "theo_loai_ngay"

    def ve(self) -> Figure:
        """Ve cac cum cot chenh lech theo loai ngay (ngay thuong, cuoi tuan).

        Tra ve:
            Doi tuong Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        return self._ve_chenh_lech("loai_ngay")


class BieuDoSoGioQuanSat(BieuDoCoSo):
    """Bieu do so quan-gio du dieu kien so sanh cua cac nhom thoi tiet."""

    ma = "so_gio_quan_sat"

    def ve(self) -> Figure:
        """Ve cot so quan-gio du dieu kien so sanh cua tung nhom thoi tiet.

        Tra ve:
            Doi tuong Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        so_gio = self._so_gio_theo_nhom()
        hinh, truc = self._tao_hinh()
        cac_nhom = self._cac_nhom()
        so_co_du_lieu = 0
        for vi_tri, nhom in enumerate(cac_nhom):
            thanh = truc.bar(vi_tri, so_gio[nhom], color=self._lay("mau", nhom),
                             label=self._nhan(nhom))
            truc.bar_label(thanh, labels=[self.dinh_dang_so(so_gio[nhom])],
                           color=self._mau_chu("chu"))
            if so_gio[nhom] == 0:
                self._ghi_khong_du(truc, vi_tri, doi_len=22)
            else:
                so_co_du_lieu += 1
        if so_co_du_lieu == 0:
            self._ghi_chu_khong_o_nao_du_dieu_kien(truc, (0.0, 1.0))
        truc.set_xticks(range(len(cac_nhom)), [self._nhan(n) for n in cac_nhom])
        truc.set_xlim(-0.5, len(cac_nhom) - 0.5)
        self._dat_nhan_truc(truc, "nhom_thoi_tiet", "so_gio")
        self._tao_chu_giai(truc)
        hinh.tight_layout()
        return hinh


class BieuDoBiThuongMoiVu(BieuDoCoSo):
    """Bieu do so nguoi bi thuong trung binh tren moi vu tai nan."""

    ma = "bi_thuong_moi_vu"

    def ve(self) -> Figure:
        """Ve chi tieu nguoi bi thuong/vu

        Tra ve:
            Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        return self._ve_thuong_vong("so_nguoi_bi_thuong_moi_vu")


class BieuDoTuVongTren1000Vu(BieuDoCoSo):
    """Bieu do so nguoi tu vong tren 1000 vu tai nan."""

    ma = "tu_vong_tren_1000_vu"

    def ve(self) -> Figure:
        """Ve chi tieu nguoi tu vong/1000 vu

        Tra ve:
            Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        return self._ve_thuong_vong("so_nguoi_tu_vong_tren_1000_vu")


class BoHinhDaVe:
    """Danh sach cac hinh da ghi ra dia, tra cuu duoc theo vi tri hoac theo ten tep.

    Tham so:
        cac_duong_dan: cac tep png da ghi, mac dinh rong.
    """

    def __init__(self, cac_duong_dan: list[Path] | None = None) -> None:
        self._cac_duong_dan = list(cac_duong_dan or [])

    def __getitem__(self, khoa: int | str) -> Path:
        """Tra cuu duong dan hinh theo so thu tu hoac theo ten tep.

        Tham so:
            khoa: so thu tu (int) hoac ten tep, co hoac khong co duoi .png (str).

        Tra ve:
            Duong dan tep hinh.

        Ngoai le:
            IndexError: khi so thu tu vuot khoang.
            LoiDuAnError: khi khong co hinh nao mang ten do.
        """
        if isinstance(khoa, int):
            return self._cac_duong_dan[khoa]
        for duong_dan in self._cac_duong_dan:
            if khoa in (duong_dan.name, duong_dan.stem):
                return duong_dan
        raise LoiDuAnError(f"Khong tim thay hinh: {khoa}")

    def __len__(self) -> int:
        """So hinh da ghi."""
        return len(self._cac_duong_dan)

    def __repr__(self) -> str:
        """Chuoi mo ta gom so hinh va ten cac tep."""
        ten = [p.name for p in self._cac_duong_dan]
        return f"BoHinhDaVe(so_hinh={len(self)}, tep={ten})"

    def them(self, duong_dan: Path) -> None:
        """Them mot tep hinh vua ghi vao danh sach.

        Tham so:
            duong_dan: duong dan tep png da ghi.
        """
        self._cac_duong_dan.append(duong_dan)

    @property
    def danh_sach(self) -> list[Path]:
        """Ban sao danh sach duong dan, dung lam gia tri tra ve cua ve_bieu_do."""
        return list(self._cac_duong_dan)


class BoVeBieuDo:
    """Dieu phoi viec ve cac bieu do ket qua va gom cac tep da ghi.

    Tham so:
        df: bang quan-gio da lam sach, moi dong la mot (quan, gio_utc).
        thu_muc_ra: thu muc ghi cac tep png.
        cau_hinh: cau hinh du an; mac dinh doc cau_hinh.yaml o thu muc goc.

    Ngoai le:
        BangRongError: khi df rong.
        ThieuCotError: khi df thieu cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        CauHinhError: khi cau_hinh thieu muc `phan_tich` hoac `bieu_do`.
    """

    CAC_BIEU_DO: tuple[type[BieuDoCoSo], ...] = (
        BieuDoChenhLechThoiTiet,
        BieuDoTheoKhungGio,
        BieuDoTheoLoaiNgay,
        BieuDoSoGioQuanSat,
        BieuDoBiThuongMoiVu,
        BieuDoTuVongTren1000Vu
    )

    def __init__(self, df: pd.DataFrame, thu_muc_ra: str | Path,
                 cau_hinh: CauHinh | None = None) -> None:
        self.cau_hinh = CauHinh.tu_tep_yaml() if cau_hinh is None else cau_hinh
        self.thu_muc_ra = Path(thu_muc_ra)
        cot_nhom = str(self.cau_hinh["phan_loai_thoi_tiet.cot_ket_qua"])
        cot_gio = str(self.cau_hinh["phan_loai_thoi_tiet.cot_thoi_gian"])
        cot_so_vu = str(self.cau_hinh["phan_tich.cot_so_vu"])
        cot_thuong_vong = list(self.cau_hinh["phan_tich.cot_thuong_vong"])
        self._cot_bat_buoc = list(dict.fromkeys(
            [*TongHopThoiTiet.COT_KIEM_SOAT, cot_gio, cot_nhom, cot_so_vu, *cot_thuong_vong]))
        self._kiem_tra_du_lieu(df)
        self.tong_hop = TongHopThoiTiet(df, self.cau_hinh["phan_tich"])

    def _kiem_tra_du_lieu(self, df: pd.DataFrame) -> None:
        """Kiem tra dau vao: khong rong, du cot bat buoc, cot bat buoc khong toan gia tri thieu."""
        if df.empty:
            raise BangRongError("Bang ve bieu do rong")
        thieu = [cot for cot in self._cot_bat_buoc if cot not in df.columns]
        if thieu:
            raise ThieuCotError(f"Thieu cot ve bieu do: {thieu}")
        cot_thuong_vong = self.cau_hinh["phan_tich.cot_thuong_vong"]
        for cot in self._cot_bat_buoc:
            if cot in cot_thuong_vong:
                continue
            if df[cot].isna().all():
                raise CotToanThieuError(f"Cot {cot} toan gia tri thieu")

    def ve_tat_ca(self) -> BoHinhDaVe:
        """Ve va luu cac bieu do khai bao trong CAC_BIEU_DO.

        Moi bieu do dung chung doi tuong tong hop va duoc luu vao thu_muc_ra.

        Tra ve:
            BoHinhDaVe chua duong dan cac hinh da ghi.

        Ngoai le:
            CauHinhError: khi thieu muc cau hinh cua mot bieu do.
            ThieuCotError: khi bang so lieu cua mot bieu do thieu cot.
        """
        cau_hinh_hinh = self.cau_hinh["bieu_do"]
        bo_hinh = BoHinhDaVe()
        for lop_bieu_do in self.CAC_BIEU_DO:
            bieu_do = lop_bieu_do(self.tong_hop, cau_hinh_hinh)
            duong_dan = bieu_do.luu(self.thu_muc_ra)
            bo_hinh.them(duong_dan)
        return bo_hinh


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do va luu thanh tep png.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc ghi cac tep png.

    Tra ve:
        Danh sach duong dan cac tep hinh da ghi.

    Ngoai le:
        BangRongError: khi df rong.
        ThieuCotError: khi df thieu cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    return BoVeBieuDo(df, thu_muc_ra).ve_tat_ca().danh_sach