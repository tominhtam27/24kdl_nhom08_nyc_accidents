"""Ve bieu do ket qua tu so lieu cua TongHopThoiTiet."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path

import pandas as pd
from matplotlib import colormaps
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

from .cau_hinh import CauHinh
from .lop_co_so import (
    BangRongError,
    CauHinhError,
    CotToanThieuError,
    LoiDuAnError,
    ThieuCotError,
)
from .phan_tich import TongHopThoiTiet


class BieuDoCoSo(ABC):
    """Lop truu tuong dinh nghia giao dien chung cho cac bieu do.

    Gom cac thao tac dung chung: doc cau hinh, dinh dang so lieu, dat nhan truc,
    tao chu giai va luu tep png.

    Moi lop con tu khai bao ma bieu do va cai de phuong thuc ve() de the hien
    noi dung rieng cua tung bieu do.

    Tham so:
        tong_hop: doi tuong TongHopThoiTiet cung cap so lieu da tong hop,
                thong nhat voi ket qua trong tom_tat.json.
        cau_hinh: muc `bieu_do` cua cau_hinh.yaml, quy dinh kich thuoc, mau sac,
                nhan, ten tep va thu tu hien thi.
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
        """Lay ten tep PNG tuong ung voi ma bieu do.

        Tra ve:
            Ten tep hinh duoc khai bao trong muc ten_tep.

        Ngoai le:
            CauHinhError: khi thieu ten tep cua bieu do trong cau hinh.
        """
        return str(self._lay("ten_tep", self.ma))

    @staticmethod
    def dinh_dang_phan_tram(gia_tri: float) -> str:
        """Dinh dang phan tram chenh lech theo quy uoc tieng Viet.

        Tham so:
            gia_tri: gia tri phan tram da tinh, khong can nhan them 100.

        Tra ve:
            Chuoi phan tram co dau va hai chu so thap phan.
            Tra ve chuoi rong neu gia tri bi thieu.
        """
        if pd.isna(gia_tri):
            return ""
        return f"{gia_tri:+,.2f}%".translate(str.maketrans(".,", ",."))

    @staticmethod
    def dinh_dang_so(gia_tri: float) -> str:
        """Dinh dang so nguyen theo quy uoc tieng Viet.

        Tham so:
            gia_tri: gia tri so can hien thi.

        Tra ve:
            Chuoi duoc lam tron den so nguyen,
            dung dau cham de phan cach hang nghin.
        """
        return f"{gia_tri:,.0f}".replace(",", ".")

    @staticmethod
    def dinh_dang_so_thap_phan(gia_tri: float, so_le: int = 2) -> str:
        """Dinh dang so thap phan.

        Tham so:
            gia_tri: gia tri so can hien thi.
            so_le: so chu so sau dau phay, mac dinh la 2.

        Tra ve:
            Chuoi dung dau cham phan cach hang nghin
            va dau phay phan cach phan thap phan.
        """
        return f"{gia_tri:,.{so_le}f}".translate(str.maketrans(".,", ",."))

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
            raise CauHinhError(f"khong co trong cau_hinh.yaml: bieu_do.{'.'.join(khoa)}") from loi
        return gia_tri

    def _nhan(self, gia_tri: str) -> str:
        """Nhan hien thi cua mot gia tri; khong co trong cau hinh thi giu nguyen gia tri."""
        return str(self._lay("nhan").get(gia_tri, gia_tri))

    def _phong_cach(self, khoa: str) -> str:
        """Tra mau hoac ten thang mau trong muc phong_cach cua cau hinh."""
        return str(self._lay("phong_cach", khoa))

    def _nhan_truc(self, khoa: str) -> str:
        """Lay nhan truc hoac ghi chu tu muc nhan_truc trong cau hinh."""
        return str(self._lay("nhan_truc", khoa))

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
        hinh = Figure(figsize=(rong, cao), facecolor=self._phong_cach("nen"))
        truc = hinh.subplots()
        truc.set_facecolor(self._phong_cach("nen"))
        truc.set_title(
            str(self._lay("tieu_de", self.ma)),
            color=self._phong_cach("tieu_de"),
            fontsize=16,
            fontweight="bold",
            pad=18,
        )
        truc.grid(axis="x", color=self._phong_cach("luoi"), linewidth=0.8)
        truc.set_axisbelow(True)
        truc.margins(x=0.2, y=0.12)
        truc.tick_params(colors=self._phong_cach("chu"), labelsize=11)  # dinh dang vach chia
        truc.xaxis.set_major_formatter(FuncFormatter(self._dinh_dang_vach_chia))
        for ten, canh in truc.spines.items():
            canh.set_visible(ten in ("left", "bottom"))
            canh.set_color(self._phong_cach("chu_phu"))
        return hinh, truc

    def _dat_nhan_truc(self, truc: Axes, khoa_x: str, khoa_y: str) -> None:
        """Dat nhan truc x, y theo cau hinh."""
        truc.set_xlabel(
            self._nhan_truc(khoa_x), color=self._phong_cach("chu"), fontsize=12, labelpad=10
        )
        truc.set_ylabel(
            self._nhan_truc(khoa_y), color=self._phong_cach("chu"), fontsize=12, labelpad=10
        )

    def _tao_chu_giai(
        self,
        truc: Axes,
        khoa_na: str = "khong_du_dieu_kien",
        cac_muc: list | None = None,
        co_tieu_de: bool = True,
        co_na: bool = False,
    ) -> None:
        """Tao chu giai va dinh dang theo cau hinh cua bieu do.

        Tham so:
            truc: truc cua bieu do can tao chu giai.
            khoa_na: khoa trong nhan_truc dung de giai thich
                nguyen nhan khong co du lieu.
            cac_muc: danh sach cac doi tuong trong chu giai.
                Neu la None, tu dong lay tu cac doi tuong da ve.
            co_tieu_de: cho biet co hien thi tieu de chu giai hay khong.
            co_na: cho biet co can them muc giai thich n/a hay khong.

        Khong tao chu giai neu khong co muc nao can hien thi.
        """
        if cac_muc is None:
            cac_muc, _ = truc.get_legend_handles_labels()
        cac_muc = list(cac_muc)
        if co_na:
            nhan_na = self._nhan_truc(khoa_na)
            cac_muc.append(Patch(facecolor=self._phong_cach("khong_du"), label=f"n/a - {nhan_na}"))
        if not cac_muc:
            return  # khong tao chu giai rong
        tieu_de = None
        if co_tieu_de:
            tieu_de = str(self._nhan_truc("nhom_thoi_tiet"))
        chu_giai = truc.legend(
            handles=cac_muc, title=tieu_de, loc="upper left", bbox_to_anchor=(1.02, 1), fontsize=9
        )
        chu_giai.get_frame().set_facecolor(self._phong_cach("nen"))
        chu_giai.get_frame().set_edgecolor(self._phong_cach("luoi"))
        chu_giai.get_title().set_color(self._phong_cach("chu"))
        for dong in chu_giai.get_texts():
            dong.set_color(self._phong_cach("chu"))

    def _kiem_tra_bang(self, bang: pd.DataFrame, cac_cot: list[str]) -> None:
        """Kiem tra du cot. Bang co du cot nhung 0 dong la hop le: moi o da bi loai."""
        thieu = [cot for cot in cac_cot if cot not in bang.columns]
        if thieu:
            raise ThieuCotError(f"Bieu do {self.ma} thieu cot: {thieu}")

    def _ghi_khong_du(self, truc: Axes, vi_tri: float) -> None:
        """Ghi chu n/a tai vi tri nhom khong co ket qua."""
        truc.annotate(
            "n/a",
            (0, vi_tri),
            xytext=(6, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=10,
            color=self._phong_cach("chu"),
            bbox={"facecolor": self._phong_cach("khong_du"), "edgecolor": "none", "pad": 2},
        )

    @staticmethod
    def _dinh_dang_vach_chia(gia_tri: float, vi_tri: int) -> str:
        """Dinh dang nhan vach chia truc so theo quy uoc tieng Viet."""
        return f"{gia_tri:,.12g}".translate(str.maketrans(".,", ",."))


class BieuDoChenhLechThoiTiet(BieuDoCoSo):
    """Bieu do cot ngang chenh lech so voi gio kho."""

    ma = "chenh_lech_thoi_tiet"

    def ve(self) -> Figure:
        """Ve bieu do cot ngang chenh lech so voi gio kho.

        Moi cot bieu dien phan tram chenh lech cua mot nhom
        thoi tiet. Nhan truc tung kem so quan-gio du dieu kien.

        Gia tri bang 0 duoc hien thi la +0,00%.
        Nhom khong du dieu kien so sanh duoc ghi n/a.

        Tra ve:
            Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang tong hop thieu cot can ve.
            CauHinhError: khi thieu khoa cau hinh cua bieu do.
        """
        bang = self.tong_hop.tinh_chenh_lech_so_voi_gio_kho([])
        self._kiem_tra_bang(bang, [self.COT_NHOM, self.COT_CHENH])
        hinh, truc = self._tao_hinh()
        cac_nhom = self._cac_nhom()
        so_gio = self._so_gio_theo_nhom()
        nhan_y = []
        cac_chenh = []
        don_vi = self._nhan_truc("don_vi_quan_sat")
        truc.axvline(
            0,
            color=self._phong_cach("duong_chuan"),
            linewidth=1.2,
            label=self._nhan_truc("moc_gio_kho"),
        )

        for vi_tri, nhom in enumerate(cac_nhom):
            dong = bang[bang[self.COT_NHOM] == nhom]
            if dong.empty:
                chenh = float("nan")
            else:
                chenh = self._chuyen_thanh_so(dong[self.COT_CHENH].iloc[0])
            thanh = truc.barh(vi_tri, chenh, height=0.6, color=self._lay("mau", nhom))

            if pd.isna(chenh):
                self._ghi_khong_du(truc, vi_tri)
            else:
                truc.bar_label(
                    thanh,
                    labels=[self.dinh_dang_phan_tram(chenh)],
                    padding=4,
                    color=self._phong_cach("chu"),
                )
                cac_chenh.append(chenh)

            n = self.dinh_dang_so(so_gio[nhom])
            nhan_y.append(f"{self._nhan(nhom)}\n(n = {n} {don_vi})")

        truc.set_yticks(range(len(cac_nhom)), nhan_y)
        truc.set_ylim(len(cac_nhom) - 0.5, -0.5)

        # Dam bao truc so chua moc 0 va du cho ghi nhan
        trai = min([0] + cac_chenh)
        phai = max([0] + cac_chenh)
        khoang = phai - trai
        if khoang == 0:
            khoang = 1
        truc.set_xlim(trai - 0.2 * khoang if trai < 0 else 0, phai + 0.2 * khoang)
        self._dat_nhan_truc(truc, "chenh_phan_tram", "nhom_thoi_tiet")
        self._tao_chu_giai(truc, co_tieu_de=False, co_na=len(cac_chenh) < len(cac_nhom))
        hinh.tight_layout()
        return hinh


class BieuDoChenhLechTheoThoiGian(BieuDoCoSo):
    """Bieu do nhiet chenh lech theo khung gio va loai ngay.

    Moi hang ung voi mot nhom thoi tiet.
    Cac cot duoc chia thanh hai cum: khung gio va loai ngay.
    """

    ma = "chenh_lech_theo_thoi_gian"

    def _tao_ma_tran(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Tao ma tran chenh lech va ma tran so quan-gio.

        Hai ma tran co cung thu tu hang va cot theo cau hinh.
        O khong du dieu kien co chenh lech la NaN va so gio bang 0.

        Tra ve:
            Hai DataFrame lan luot chua phan tram chenh lech
            va so quan-gio quan sat.

        Ngoai le:
            ThieuCotError: khi bang tong hop thieu cot can thiet.
            LoiDuAnError: khi co gia tri thoi gian ngoai cau hinh.
        """
        cac_nhom = self._cac_nhom()
        cac_ma_tran = []
        cac_so_gio = []

        for cot in ["khung_gio", "loai_ngay"]:
            bang = self.tong_hop.tinh_chenh_lech_so_voi_gio_kho([cot])

            self._kiem_tra_bang(
                bang,
                [self.COT_NHOM, cot, self.COT_CHENH, self.COT_SO_GIO],
            )

            thu_tu = self._lay("thu_tu_gia_tri", cot)

            # Kiem tra truoc khi reindex de tranh mat du lieu
            gia_tri_la = set(bang[cot]) - set(thu_tu)
            if gia_tri_la:
                raise LoiDuAnError(f"Cot {cot} co gia tri la: {gia_tri_la}")

            # Tao ma tran phan tram chenh lech
            ma_tran = bang.pivot(
                index=self.COT_NHOM,
                columns=cot,
                values=self.COT_CHENH,
            )
            ma_tran = ma_tran.reindex(index=cac_nhom, columns=thu_tu)
            cac_ma_tran.append(ma_tran)

            # Tao ma tran so quan-gio tuong ung.
            bang_n = bang.pivot(
                index=self.COT_NHOM,
                columns=cot,
                values=self.COT_SO_GIO,
            )
            cac_so_gio.append(
                bang_n.reindex(index=cac_nhom, columns=thu_tu)
            )

        # Ghep hai cum cot theo chieu ngang.
        ma_tran = pd.concat(cac_ma_tran, axis=1)
        ma_tran = ma_tran.apply(pd.to_numeric).astype(float)
        so_gio = pd.concat(cac_so_gio, axis=1).fillna(0)
        return ma_tran, so_gio

    def _ghi_nhan_o(
        self,
        truc: Axes,
        ma_tran: pd.DataFrame,
        so_gio: pd.DataFrame,
        gioi_han: float,
    ) -> None:
        """Ghi phan tram chenh lech va so quan-gio vao tung o.

        Tham so:
            truc: truc cua bieu do nhiet.
            ma_tran: ma tran phan tram chenh lech.
            so_gio: ma tran so quan-gio quan sat.
            gioi_han: gia tri tuyet doi lon nhat cua thang mau.

        O thieu du lieu duoc ghi n/a.
        O co nen dam su dung mau chu sang de de doc.
        """
        for i in range(len(ma_tran.index)):
            for j in range(len(ma_tran.columns)):
                gia_tri = ma_tran.iloc[i, j]
                n = self.dinh_dang_so(so_gio.iloc[i, j])

                mau_chu = self._phong_cach("chu")

                if pd.isna(gia_tri):
                    nhan = "n/a"
                else:
                    nhan = self.dinh_dang_phan_tram(gia_tri)

                    # Tang do tuong phan khi mau nen dam
                    if abs(gia_tri) > gioi_han * 0.55:
                        mau_chu = self._phong_cach("nen")

                # Dong tren hien thi phan tram chenh lech
                truc.text(
                    j,
                    i - 0.11,
                    nhan,
                    ha="center",
                    va="center",
                    fontsize=11,
                    fontweight="bold",
                    color=mau_chu,
                )

                # Dong duoi hien thi so quan-gio quan sat
                truc.text(
                    j,
                    i + 0.18,
                    f"n = {n}",
                    ha="center",
                    va="center",
                    fontsize=9,
                    color=mau_chu,
                )

    def _dat_nhan_ma_tran(
        self,
        truc: Axes,
        ma_tran: pd.DataFrame,
    ) -> None:
        """Dat nhan hang, nhan cot va tieu de hai cum thoi gian.

        Thu tu nhan duoc lay truc tiep tu ma tran da sap xep
        de dam bao nhan khop voi vi tri cua du lieu.
        """
        cac_nhom = ma_tran.index
        cac_cot = ma_tran.columns

        # Dat nhan cot va nhan hang
        truc.set_xticks(
            range(len(cac_cot)),
            [self._nhan(c).replace(" (", "\n(") for c in cac_cot],
        )

        truc.set_yticks(
            range(len(cac_nhom)),
            [self._nhan(nhom) for nhom in cac_nhom],
        )

        truc.xaxis.tick_top()

        # Phan cach cum khung gio va cum loai ngay
        so_cot_gio = len(self._lay("thu_tu_gia_tri", "khung_gio"))

        truc.axvline(
            so_cot_gio - 0.5,
            color=self._phong_cach("nen"),
            linewidth=5,
        )

        truc.text(
            (so_cot_gio - 1) / 2,
            1.17,
            self._nhan_truc("khung_gio"),
            transform=truc.get_xaxis_transform(),
            ha="center",
            fontweight="bold",
        )

        truc.text(
            (so_cot_gio + len(cac_cot) - 1) / 2,
            1.17,
            self._nhan_truc("loai_ngay"),
            transform=truc.get_xaxis_transform(),
            ha="center",
            fontweight="bold",
        )

        truc.set_title(
            truc.get_title(),
            fontsize=16,
            fontweight="bold",
            color=self._phong_cach("tieu_de"),
            pad=65,
        )

    def ve(self) -> Figure:
        """Ve bieu do nhiet chenh lech theo dac diem thoi gian.

        Thang mau doi xung qua moc 0 phan tram.
        Moi o hien thi chenh lech va so quan-gio quan sat.

        Tra ve:
            Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang tong hop thieu cot can ve.
            CauHinhError: khi thieu khoa cau hinh.
            LoiDuAnError: khi co gia tri thoi gian ngoai danh muc.
        """
        ma_tran, so_gio = self._tao_ma_tran()
        gioi_han = ma_tran.abs().max().max()   # xac dinh gioi han thang mau doi xung qua 0

        # Dung khoang [-1, 1] khi tat ca cac o deu thieu
        # hoac deu bang 0 de tranh thang mau suy bien.
        if pd.isna(gioi_han) or gioi_han == 0:
            gioi_han = 1

        hinh, truc = self._tao_hinh()
        truc.grid(False)

        # Dung mau rieng cho cac o thieu du lieu
        bang_mau = colormaps[
            self._phong_cach("thang_mau_nhiet")
        ].with_extremes(
            bad=self._phong_cach("khong_du")
        )

        anh = truc.imshow(
            ma_tran.to_numpy(),
            cmap=bang_mau,
            vmin=-gioi_han,
            vmax=gioi_han,
            aspect="auto",
        )

        # Ve duong phan cach giua cac o
        for i in range(1, len(ma_tran.index)):
            truc.axhline(
                i - 0.5,
                color=self._phong_cach("nen"),
                linewidth=1,
            )

        for j in range(1, len(ma_tran.columns)):
            truc.axvline(
                j - 0.5,
                color=self._phong_cach("nen"),
                linewidth=1,
            )

        self._ghi_nhan_o(truc, ma_tran, so_gio, gioi_han)
        self._dat_nhan_ma_tran(truc, ma_tran)

        # Them thanh mau bieu dien muc chenh lech
        hinh.colorbar(
            anh,
            ax=truc,
            orientation="horizontal",
            pad=0.12,
            fraction=0.05,
            aspect=40,
            label=self._nhan_truc("chenh_phan_tram"),
            format=FuncFormatter(self._dinh_dang_vach_chia),
        )

        self._dat_nhan_truc(
            truc, "dac_diem_thoi_gian", "nhom_thoi_tiet"
        )

        self._tao_chu_giai(
            truc,
            co_tieu_de=False,
            co_na=ma_tran.isna().any().any(),
        )

        hinh.tight_layout()
        return hinh


class BieuDoSoGioQuanSat(BieuDoCoSo):
    """Bieu do vanh khuyen so quan-gio du dieu kien."""

    ma = "so_gio_quan_sat"

    def ve(self) -> Figure:
        """Ve co cau so quan-gio cua cac nhom thoi tiet.

        Tra ve:
            Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        so_gio = self._so_gio_theo_nhom()
        cac_nhom = self._cac_nhom()
        cac_so_gio = [so_gio[nhom] for nhom in cac_nhom]
        cac_mau = [self._lay("mau", nhom) for nhom in cac_nhom]
        tong_so_gio = sum(cac_so_gio)
        hinh, truc = self._tao_hinh()
        truc.grid(False)
        if tong_so_gio > 0:
            truc.pie(
                cac_so_gio,
                colors=cac_mau,
                startangle=90,
                wedgeprops={"width": 0.4, "edgecolor": self._phong_cach("nen")},
                # An nhan duoi 3% de tranh bi chong chu
                autopct=lambda p: self.dinh_dang_so_thap_phan(p, 2) + "%" if p >= 3 else "",
                pctdistance=0.8,
                textprops={"color": self._phong_cach("chu"), "fontweight": "bold"},
            )
        else:
            truc.set_xlim(-1.2, 1.2)
            truc.set_ylim(-1.2, 1.2)
            truc.text(
                0,
                -0.35,
                self._nhan_truc("khong_du_dieu_kien"),
                ha="center",
                fontsize=10,
                color=self._phong_cach("chu_phu"),
            )

        # Ghi tong so quan-gio o giua
        truc.text(
            0,
            0.08,
            self.dinh_dang_so(tong_so_gio),
            ha="center",
            va="center",
            fontsize=24,
            fontweight="bold",
            color=self._phong_cach("tieu_de"),
        )

        truc.text(
            0,
            -0.12,
            self._nhan_truc("don_vi_quan_sat"),
            ha="center",
            va="center",
            fontsize=12,
            color=self._phong_cach("chu_phu"),
        )

        # Tao chu giai gom so luong va ty trong
        cac_muc = []
        for nhom in cac_nhom:
            n = so_gio[nhom]
            if tong_so_gio > 0:
                ty_trong = self.dinh_dang_so_thap_phan(n / tong_so_gio * 100) + "%"
            else:
                ty_trong = "n/a"
            nhan = f"{self._nhan(nhom)}: {self.dinh_dang_so(n)} ({ty_trong})"
            cac_muc.append(Patch(facecolor=self._lay("mau", nhom), label=nhan))

        truc.set_aspect("equal")
        truc.axis("off")
        self._tao_chu_giai(truc, cac_muc=cac_muc, co_na=tong_so_gio == 0)
        hinh.tight_layout()
        return hinh


class BieuDoThuongVong(BieuDoCoSo):
    """Lop cha dung chung cho cac bieu do thuong vong.

    Cung cap cach ve bieu do diem ngang, hien thi so vu
    tai nan va duong tham chieu cua nhom gio kho.

    Cac lop con lua chon chi tieu thuong vong can the hien.
    """

    def _ve_thuong_vong(self, cot_chi_tieu: str, so_le: int = 2) -> Figure:
        """Ve bieu do diem ngang cho chi tieu thuong vong.

        Tham so:
            cot_chi_tieu: ten cot chi tieu trong bang tong hop.
            so_le: so chu so thap phan cua nhan gia tri.

        Tra ve:
            Figure chua ghi ra tep.

        Ngoai le:
            ThieuCotError: khi bang so lieu thieu cot can ve.
        """
        bang = self.tong_hop.thong_ke_theo_nhom([self.COT_NHOM])
        self._kiem_tra_bang(bang, [self.COT_NHOM, "tong_so_vu", cot_chi_tieu])
        hinh, truc = self._tao_hinh()
        nhom_goc = self.tong_hop.nhom_goc
        cac_nhom = [nhom_goc] + self._cac_nhom()
        nhan_y = []
        cac_gia_tri = []
        gia_tri_gio_kho = float("nan")
        don_vi = self._nhan_truc("don_vi_so_vu")
        for vi_tri, nhom in enumerate(cac_nhom):
            dong = bang[bang[self.COT_NHOM] == nhom]
            if dong.empty:
                so_vu = 0
                gia_tri = float("nan")
            else:
                so_vu = int(dong["tong_so_vu"].iloc[0])
                gia_tri = self._chuyen_thanh_so(dong[cot_chi_tieu].iloc[0])

            # Ve diem theo chieu ngang
            truc.scatter(
                gia_tri, vi_tri, color=self._lay("mau", nhom), s=110, zorder=3, clip_on=False
            )

            if pd.isna(gia_tri):
                self._ghi_khong_du(truc, vi_tri)
            else:
                truc.annotate(
                    self.dinh_dang_so_thap_phan(gia_tri, so_le),
                    (gia_tri, vi_tri),
                    xytext=(9, 0),
                    textcoords="offset points",
                    ha="left",
                    va="center",
                    color=self._phong_cach("chu"),
                )
                cac_gia_tri.append(gia_tri)

            # Luu gia tri tham chieu cua gio kho
            if nhom == nhom_goc:
                gia_tri_gio_kho = gia_tri

            n = self.dinh_dang_so(so_vu)
            nhan_y.append(f"{self._nhan(nhom)}\n(n = {n} {don_vi})")

        # Chi ve duong tham chieu khi co du lieu gio kho
        if not pd.isna(gia_tri_gio_kho):
            truc.axvline(
                gia_tri_gio_kho,
                color=self._phong_cach("duong_chuan"),
                linestyle="--",
                linewidth=1.5,
                label=self._nhan_truc("muc_gio_kho"),
            )

        truc.set_yticks(range(len(cac_nhom)), nhan_y)
        truc.set_ylim(len(cac_nhom) - 0.5, -0.5)
        lon_nhat = max(cac_gia_tri, default=0)
        truc.set_xlim(0, lon_nhat * 1.25 if lon_nhat > 0 else 1)
        self._dat_nhan_truc(truc, cot_chi_tieu, "nhom_thoi_tiet")
        self._tao_chu_giai(
            truc,
            khoa_na="khong_du_thuong_vong",
            co_tieu_de=False,
            co_na=len(cac_gia_tri) < len(cac_nhom),
        )
        hinh.tight_layout()
        return hinh


class BieuDoBiThuongMoiVu(BieuDoThuongVong):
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


class BieuDoTuVongTren1000Vu(BieuDoThuongVong):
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
        """Lay danh sach duong dan cac tep hinh da ghi.

        Tra ve:
            Ban sao danh sach duong dan theo thu tu da them,
            tranh lam thay doi danh sach noi bo cua doi tuong.
        """
        return list(self._cac_duong_dan)


class BoVeBieuDo:
    """Kiem tra du lieu dau vao va dieu phoi viec ve bieu do.

    Tham so:
        df: bang quan-gio da lam sach, moi dong la mot (quan, gio_utc).
        thu_muc_ra: thu muc ghi cac tep png.
        cau_hinh: cau hinh du an, mac dinh doc cau_hinh.yaml.

    Ngoai le:
        BangRongError: khi df rong.
        ThieuCotError: khi df thieu cot bat buoc, ke ca cot thuong vong.
        CotToanThieuError: khi mot cot bat buoc ngoai cac cot
                        thuong vong toan gia tri thieu.
        CauHinhError: khi khong doc duoc cau hinh hoac thieu khoa cau hinh
                    can thiet khi khoi tao.
    """

    CAC_BIEU_DO: tuple[type[BieuDoCoSo], ...] = (
        BieuDoChenhLechThoiTiet,
        BieuDoChenhLechTheoThoiGian,
        BieuDoSoGioQuanSat,
        BieuDoBiThuongMoiVu,
        BieuDoTuVongTren1000Vu,
    )

    def __init__(
        self, df: pd.DataFrame, thu_muc_ra: str | Path, cau_hinh: CauHinh | None = None
    ) -> None:
        self.cau_hinh = CauHinh.tu_tep_yaml() if cau_hinh is None else cau_hinh
        self.thu_muc_ra = Path(thu_muc_ra)
        self.tong_hop = TongHopThoiTiet(df, self.cau_hinh["phan_tich"])
        cot_nhom = str(self.cau_hinh["phan_loai_thoi_tiet.cot_ket_qua"])
        cot_gio = str(self.cau_hinh["phan_loai_thoi_tiet.cot_thoi_gian"])
        cot_so_vu = str(self.cau_hinh["phan_tich.cot_so_vu"])
        cot_thuong_vong = list(self.cau_hinh["phan_tich.cot_thuong_vong"])
        self._cot_bat_buoc = list(
            dict.fromkeys(
                [*self.tong_hop.cot_kiem_soat, cot_gio, cot_nhom, cot_so_vu, *cot_thuong_vong]
            )
        )
        self._kiem_tra_du_lieu(df)

    def _kiem_tra_du_lieu(self, df: pd.DataFrame) -> None:
        """Kiem tra tinh hop le cua bang du lieu truoc khi ve.

        Cac cot thuong vong bat buoc phai ton tai nhung duoc
        phep toan gia tri thieu. Khi do, bieu do tuong ung
        hien thi n/a cho chi tieu khong tinh duoc.

        Tham so:
            df: bang du lieu quan-gio da lam sach.

        Ngoai le:
            BangRongError: khi bang dau vao rong.
            ThieuCotError: khi thieu mot hoac nhieu cot bat buoc.
            CotToanThieuError: khi cot bat buoc ngoai cac cot
                thuong vong toan gia tri thieu.
        """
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
        Danh sach duong dan cac tep hinh png da ghi.

    Ngoai le:
        BangRongError: khi df rong.
        ThieuCotError: khi df thieu cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc ngoai
            cac cot thuong vong toan gia tri thieu.
        CauHinhError: khi thieu khoa cau hinh can thiet.
        LoiDuAnError: khi du lieu khong hop le trong qua trinh
            tong hop hoac ve bieu do.
        OSError: khi khong tao duoc thu muc hoac ghi duoc tep.
    """
    bo_hinh = BoVeBieuDo(df, thu_muc_ra).ve_tat_ca()
    return [bo_hinh[i] for i in range(len(bo_hinh))]
