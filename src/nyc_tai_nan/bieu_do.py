"""Ve bieu do ket qua tu so lieu cua TongHopThoiTiet."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path

import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, CauHinhError, CotToanThieuError, ThieuCotError
from .phan_tich import TongHopThoiTiet



class BieuDoCoSo(ABC):
    """Lop truu tuong: moi loai bieu do la mot lop con cai de `ve`.

    Tham so:
        tong_hop: doi tuong cung cap so lieu, de bieu do va tom_tat.json cung mot nguon so.
        cau_hinh: muc `bieu_do` cua cau_hinh.yaml (dpi, kich thuoc, ten tep, mau, nhan).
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
        """Dinh dang so thanh chuoi co dau, vi du +12.5%; gia tri thieu thanh chuoi rong.

        Tham so:
            gia_tri: so phan tram can hien thi.

        Tra ve:
            Chuoi nhan hien thi tren cot.
        """
        return "" if pd.isna(gia_tri) else f"{gia_tri:+.1f}%"

    @staticmethod
    def dinh_dang_so(gia_tri: float) -> str:
        """Dinh dang so nguyen kieu Viet Nam, dau cham ngan cach hang nghin.

        Tham so:
            gia_tri: so can hien thi.

        Tra ve:
            Chuoi, vi du 12.345.
        """
        return f"{gia_tri:,.0f}".replace(",", ".")

    @abstractmethod
    def ve(self) -> Figure:
        """Dung hinh voi day du nhan truc, don vi va chu giai.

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
        self.ve().savefig(tep, dpi=int(self._lay("dpi")), bbox_inches="tight")
        return tep

    def _lay(self, *khoa: str) -> object:
        gia_tri: object = self.cau_hinh
        try:
            for ten in khoa:
                gia_tri = gia_tri[ten]
        except (KeyError, TypeError) as loi:
            raise CauHinhError(f"bieu_do.{'.'.join(khoa)}: thieu trong cau_hinh.yaml") from loi
        return gia_tri

    def _nhan(self, gia_tri: str) -> str:
        return str(self._lay("nhan").get(gia_tri, gia_tri))

    def _tao_hinh(self) -> tuple[Figure, Axes]:
        rong, cao = self._lay("kich_thuoc", self.ma)
        hinh = Figure(figsize=(rong, cao))
        truc = hinh.subplots()
        truc.set_title(str(self._lay("tieu_de", self.ma)))
        truc.grid(axis="y", alpha=0.3)
        truc.set_axisbelow(True)
        truc.margins(y=0.12)
        return hinh, truc

    def _kiem_tra_bang(self, bang: pd.DataFrame, cac_cot: list[str]) -> None:
        if bang.empty:
            raise BangRongError(f"Bang so lieu cua hinh {self.ma} rong")
        thieu = [cot for cot in cac_cot if cot not in bang.columns]
        if thieu:
            raise ThieuCotError(f"Hinh {self.ma} thieu cot: {thieu}")

    def _nhom_hien_thi(self, bang: pd.DataFrame) -> list[str]:
        co_mat = set(bang[self.COT_NHOM])
        cac_nhom = [n for n in self._lay("thu_tu_nhom") if n in co_mat]
        if not cac_nhom:
            raise BangRongError(f"Hinh {self.ma}: khong co nhom thoi tiet nao de ve")
        return cac_nhom

    def _ve_chenh_lech(self, cot_phan_tach: str | None) -> Figure:
        theo = [cot_phan_tach] if cot_phan_tach else []
        bang = self.tong_hop.chenh_lech_so_voi_gio_kho(theo)
        self._kiem_tra_bang(bang, [self.COT_NHOM, self.COT_CHENH, self.COT_SO_GIO, *theo])
        cac_nhom = self._nhom_hien_thi(bang)
        hinh, truc = self._tao_hinh()
        if cot_phan_tach is None:
            nhan_x = []
            for vi_tri, nhom in enumerate(cac_nhom):
                dong = bang[bang[self.COT_NHOM] == nhom].iloc[0]
                thanh = truc.bar(vi_tri, dong[self.COT_CHENH], color=self._lay("mau", nhom),
                                 label=self._nhan(nhom))
                truc.bar_label(thanh, labels=[self.dinh_dang_phan_tram(dong[self.COT_CHENH])])
                so_gio = self.dinh_dang_so(dong[self.COT_SO_GIO])
                nhan_x.append(f"{self._nhan(nhom)}\n(n = {so_gio})")
            truc.set_xticks(range(len(cac_nhom)), nhan_x)
            truc.set_xlabel(str(self._lay("nhan_truc", "nhom_thoi_tiet")))
        else:
            cac_gia_tri = list(pd.unique(bang[cot_phan_tach]))
            do_rong = 0.8 / len(cac_nhom)
            for i, nhom in enumerate(cac_nhom):
                con = bang[bang[self.COT_NHOM] == nhom].set_index(cot_phan_tach)[self.COT_CHENH]
                gia_tri = [con.get(v, float("nan")) for v in cac_gia_tri]
                lech = (i - (len(cac_nhom) - 1) / 2) * do_rong
                thanh = truc.bar([j + lech for j in range(len(cac_gia_tri))], gia_tri,
                                 width=do_rong, color=self._lay("mau", nhom),
                                 label=self._nhan(nhom))
                truc.bar_label(thanh, labels=[self.dinh_dang_phan_tram(v) for v in gia_tri])
            truc.set_xticks(range(len(cac_gia_tri)), [self._nhan(v) for v in cac_gia_tri])
            truc.set_xlabel(str(self._lay("nhan_truc", cot_phan_tach)))
        truc.axhline(0, color="black", linewidth=1,
                     label=str(self._lay("nhan_truc", "moc_gio_kho")))
        truc.set_ylabel(str(self._lay("nhan_truc", "chenh_phan_tram")))
        truc.legend(title=str(self._lay("nhan_truc", "nhom_thoi_tiet")))
        hinh.tight_layout()
        return hinh


class BieuDoChenhLechThoiTiet(BieuDoCoSo):
    """Hinh 1: cot phan tram chenh lech so vu moi gio cua tung nhom thoi tiet so voi gio kho."""

    ma = "chenh_lech_thoi_tiet"

    def ve(self) -> Figure:
        """Dung bieu do cot chenh lech, duong chuan 0 phan tram la gio kho.

        Tra ve:
            Doi tuong Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        return self._ve_chenh_lech(None)


class BieuDoTheoKhungGio(BieuDoCoSo):
    """Hinh 2: chenh lech theo ban ngay va chieu toi-dem, moi nhom thoi tiet mot mau."""

    ma = "theo_khung_gio"

    def ve(self) -> Figure:
        """Dung bieu do cot nhom theo khung gio.

        Tra ve:
            Doi tuong Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        return self._ve_chenh_lech("khung_gio")


class BieuDoTheoLoaiNgay(BieuDoCoSo):
    """Hinh 3: chenh lech theo ngay thuong va cuoi tuan, moi nhom thoi tiet mot mau."""

    ma = "theo_loai_ngay"

    def ve(self) -> Figure:
        """Dung bieu do cot nhom theo loai ngay.

        Tra ve:
            Doi tuong Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        return self._ve_chenh_lech("loai_ngay")


class BieuDoSoGioQuanSat(BieuDoCoSo):
    """Hinh 4: so gio quan sat du dieu kien so sanh, de nhan ra nhom co it du lieu."""

    ma = "so_gio_quan_sat"

    def ve(self) -> Figure:
        """Dung bieu do cot so gio quan sat cua tung nhom thoi tiet.

        Tra ve:
            Doi tuong Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        bang = self.tong_hop.so_gio_quan_sat()
        self._kiem_tra_bang(bang, [self.COT_NHOM, self.COT_SO_GIO])
        hinh, truc = self._tao_hinh()
        cac_nhom = self._nhom_hien_thi(bang)
        for vi_tri, nhom in enumerate(cac_nhom):
            so_gio = bang[bang[self.COT_NHOM] == nhom][self.COT_SO_GIO].iloc[0]
            thanh = truc.bar(vi_tri, so_gio, color=self._lay("mau", nhom),
                             label=self._nhan(nhom))
            truc.bar_label(thanh, labels=[self.dinh_dang_so(so_gio)])
        truc.set_xticks(range(len(cac_nhom)), [self._nhan(n) for n in cac_nhom])
        truc.set_xlabel(str(self._lay("nhan_truc", "nhom_thoi_tiet")))
        truc.set_ylabel(str(self._lay("nhan_truc", "so_gio")))
        truc.yaxis.set_major_formatter(FuncFormatter(lambda v, _: self.dinh_dang_so(v)))
        truc.legend(title=str(self._lay("nhan_truc", "nhom_thoi_tiet")))
        hinh.tight_layout()
        return hinh


class BoHinhDaVe:
    """Danh sach cac hinh da ghi ra dia, tra cuu duoc theo vi tri hoac theo ten tep.

    Tham so:
        cac_duong_dan: cac tep png da ghi, mac dinh rong.
    """

    def __init__(self, cac_duong_dan: list[Path] | None = None) -> None:
        self._cac_duong_dan = list(cac_duong_dan or [])

    def __getitem__(self, khoa: int | str) -> Path:
        if isinstance(khoa, int):
            return self._cac_duong_dan[khoa]
        for duong_dan in self._cac_duong_dan:
            if duong_dan.stem == khoa:
                return duong_dan
        raise KeyError(khoa)

    def __len__(self) -> int:
        return len(self._cac_duong_dan)

    def __repr__(self) -> str:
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
        df: bang quan-gio da lam sach.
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
    )

    def __init__(self, df: pd.DataFrame, thu_muc_ra: str | Path,
                 cau_hinh: CauHinh | None = None) -> None:
        self.cau_hinh = CauHinh.tu_tep_yaml() if cau_hinh is None else cau_hinh
        self.thu_muc_ra = Path(thu_muc_ra)
        self._cot_bat_buoc = [
            str(self.cau_hinh["phan_loai_thoi_tiet.cot_ket_qua"]),
            str(self.cau_hinh["phan_tich.cot_so_vu"]),
        ]
        self._kiem_tra_du_lieu(df)
        self.tong_hop = TongHopThoiTiet(df, self.cau_hinh["phan_tich"])

    def _kiem_tra_du_lieu(self, df: pd.DataFrame) -> None:
        if df.empty:
            raise BangRongError("Bang ve bieu do rong")
        thieu = [cot for cot in self._cot_bat_buoc if cot not in df.columns]
        if thieu:
            raise ThieuCotError(f"Thieu cot ve bieu do: {thieu}")
        for cot in self._cot_bat_buoc:
            if df[cot].isna().all():
                raise CotToanThieuError(f"Cot {cot} toan gia tri thieu")

    def ve_tat_ca(self) -> BoHinhDaVe:
        """Ve bon bieu do va ghi vao thu_muc_ra.

        Tra ve:
            BoHinhDaVe chua duong dan cac hinh da ghi.

        Ngoai le:
            CauHinhError: khi thieu muc cau hinh cua mot bieu do.
            ThieuCotError: khi bang so lieu cua mot bieu do thieu cot.
        """
        cau_hinh_hinh = self.cau_hinh["bieu_do"]
        bo_hinh = BoHinhDaVe()
        for lop in self.CAC_BIEU_DO:
            bo_hinh.them(lop(self.tong_hop, cau_hinh_hinh).luu(self.thu_muc_ra))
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