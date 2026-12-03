package prf.prf.entities;

import jakarta.persistence.*;
import lombok.Data;

import java.util.List;

/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */

@Entity
@Table(name = "tipo_acidente")
@Data
public class TipoAcidente {

    @Id
    @Column(name = "id_tipo")
    private Long id;

    @Column(name = "descricao")
    private String descricao;

    @OneToMany(mappedBy = "tipoAcidente")
    private List<AcidenteTemTipo> tipos;
}
